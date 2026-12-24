#!/usr/bin/env python3
"""Generador de las 8 láminas 3D apaisadas (265 × 162 mm) de placas y mapas
de interconexión para guia_3D.pdf.

Regla tipográfica estricta (cuerpo 9 pt → mínimo 7,0 pt en impresión física):
  - Lienzo: 2650 × 1620 px (10 px/mm → 1 pt = 3,5278 px → 7,0 pt = 25 px).
  - Pastillas, etiquetas y filas de tarjeta: 25–26 px (7,1–7,4 pt).
  - Cabeceras de tarjeta y marcos: 26–28 px (7,4–7,9 pt).
  - Título principal: 34 px (9,6 pt).
  - La leyenda de colores se renderiza en vector por LaTeX (\\leyendapines).

Guarda todo en guia/img_3d/.
"""
import io
import math
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "montaje_lego"))

from piezas_3d import Scene3D, draw_placa_redonda, draw_placa_cuadrada
from piezas_3d.placas import (
    REDONDA_T, REDONDA_SH1_L, REDONDA_SH1_R, REDONDA_SH1_F,
    REDONDA_SH1_SUP, REDONDA_SH1_I2C, REDONDA_BZ1_CTR, REDONDA_P1,
    REDONDA_ANT1, REDONDA_SERIE1, REDONDA_BMP, REDONDA_MPU, REDONDA_SD,
    REDONDA_RGB, REDONDA_RES, REDONDA_SW1_CTR, REDONDA_J1, REDONDA_U1_CTR,
    CUADRADA_W, CUADRADA_H, CUADRADA_T, CUADRADA_U1_CTR, CUADRADA_U1_L,
    CUADRADA_U1_R, CUADRADA_SH1_L, CUADRADA_SH1_R, CUADRADA_SH1_F,
    CUADRADA_SH1_I2C, CUADRADA_SD, CUADRADA_P1, CUADRADA_BMP, CUADRADA_A03,
    CUADRADA_I2C1, CUADRADA_I2C2, CUADRADA_MPU, CUADRADA_D7, CUADRADA_D6,
    CUADRADA_SERIE1, CUADRADA_SW1, CUADRADA_J1, CUADRADA_JANT1,
)

OUT_DIR = ROOT / "guia" / "img_3d"

# Geometría de lámina apaisada (10 px/mm)
CANVAS_W, CANVAS_H = 2650, 1620
DISP_W_MM = 265.0
PT_PER_MM = 2.83465


def px_for_pt(pt: float) -> int:
    return max(12, int(round(pt * CANVAS_W / (DISP_W_MM * PT_PER_MM))))


def pt_of_px(px: int) -> float:
    return px * (DISP_W_MM * PT_PER_MM) / CANVAS_W


# Tamaños mínimos estrictos (>= 7,0 pt incluso con altura máx. 154 mm → ancho 251,9 mm)
DISP_EFF_W_MM = 251.9
T_TITLE = px_for_pt(9.6)   # 34 px
T_SUB   = px_for_pt(7.5)   # 26 px
T_CARD_H = px_for_pt(7.7)  # 27 px
T_CARD_B = px_for_pt(7.5)  # 26 px
T_PILL  = px_for_pt(7.4)   # 26 px
T_TAG   = px_for_pt(7.4)   # 26 px
MIN_USED_PX = min(T_SUB, T_CARD_B, T_PILL, T_TAG)  # 26 px -> 7,01 pt @ 251,9 mm


def pt_of_px_eff(px: int) -> float:
    return px * (DISP_EFF_W_MM * PT_PER_MM) / CANVAS_W

# Paleta oficial CanSat (AGENTS.md)
ALIM   = (200,  30,  30)
MASA   = ( 25,  25,  30)
SPI    = ( 13, 120, 120)
RADIO  = ( 37,  99, 235)
I2C    = ( 22, 140,  70)
UART   = ( 90, 100, 120)
SAT    = (190,  90,  10)
ANT    = (160, 110,   0)
EXP    = (115,  75, 160)
AVISO  = (180,  20, 110)
LIBRE  = (145, 150, 160)

# Versiones luminosas para pistas 3D sobre la PCB azul oscuro
L_ALIM  = (255,  72,  72)
L_SPI   = ( 32, 224, 212)
L_RADIO = ( 92, 168, 255)
L_I2C   = ( 68, 232, 126)
L_SAT   = (255, 154,  48)
L_ANT   = (255, 206,  42)
L_EXP   = (192, 134, 255)
L_AVISO = (255,  64, 176)
L_UART  = (196, 208, 228)

BLANCO  = (255, 255, 255)
NAVY    = ( 18,  41,  69)
CARD_BG = (247, 250, 254)
INK_TXT = ( 40,  50,  66)

# Vía D3->a8 unificada entre Cara A y Cara B (coordenada real estimada ≈ (1,2, 3,2))
VIA_D3_RED = (1.2, 3.2)


def _hex(rgb):
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def fuente(tam, bold=True):
    rutas = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for r in rutas:
        if os.path.exists(r):
            return ImageFont.truetype(r, tam)
    return ImageFont.load_default()


def render_scene_rgba(sc: Scene3D, bg=None) -> Image.Image:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = tf.name
    try:
        sc.render_png(tmp, bg=bg)
        with open(tmp, "rb") as f:
            im = Image.open(io.BytesIO(f.read())).convert("RGBA")
        return im
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def save_out(im: Image.Image, rel_path: str):
    dst = OUT_DIR / rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(dst, "PNG", optimize=True)
    return (rel_path, im.width, im.height, round(pt_of_px(MIN_USED_PX), 2))


# =============================================================================
# Primitivas 3D sobre la PCB
# =============================================================================
def trace_3d(sc: Scene3D, pts_xy, z_surf, side, color_rgb, width_px=7.2, dashed=False):
    z_h = z_surf + side * 0.06
    z_c = z_surf + side * 0.10
    L_h = sc.side_layer(side, 5.1)
    L_c = sc.side_layer(side, 5.5)
    pts_h = [[p[0], p[1], z_h] for p in pts_xy]
    pts_c = [[p[0], p[1], z_c] for p in pts_xy]
    halo_hex = "#0C1524"
    col_hex = _hex(color_rgb)
    if dashed:
        for a, b in zip(pts_h[:-1], pts_h[1:]):
            sc.add_line(a, b, halo_hex, width=width_px + 3.4, layer=L_h, dashed=False, opacity=0.72)
        for a, b in zip(pts_c[:-1], pts_c[1:]):
            sc.add_line(a, b, col_hex, width=width_px, layer=L_c, dashed=True, opacity=0.96)
    else:
        sc.add_polyline(pts_h, halo_hex, width=width_px + 3.6, layer=L_h, opacity=0.82)
        sc.add_polyline(pts_c, col_hex, width=width_px, layer=L_c, opacity=0.98)


def pad_ring_3d(sc: Scene3D, pt_xy, z_surf, side, color_rgb, r_mm=1.22, square=False):
    x, y = pt_xy
    z_r = z_surf + side * 0.14
    L_o = sc.side_layer(side, 6.0)
    L_i = sc.side_layer(side, 6.2)
    ring_col = "#FFFFFF" if color_rgb == MASA else _hex(color_rgb)
    if square:
        d = r_mm * 0.96
        poly = [[x - d, y - d, z_r], [x + d, y - d, z_r],
                [x + d, y + d, z_r], [x - d, y + d, z_r]]
    else:
        n = 20
        poly = [[x + r_mm * math.cos(2 * math.pi * k / n),
                 y + r_mm * math.sin(2 * math.pi * k / n), z_r] for k in range(n)]
    sc.add_polyline(poly, "#FFFFFF", width=5.8, layer=L_o, closed=True, opacity=0.95)
    sc.add_polyline(poly, ring_col, width=3.5, layer=L_i, closed=True, opacity=1.0)


def node_3d(sc: Scene3D, pt_xy, z_surf, side, color_rgb, r_mm=0.72):
    x, y = pt_xy
    z_n = z_surf + side * 0.16
    L_n = sc.side_layer(side, 6.5)
    sc.add_disk(x, y, z_n, r_mm * 1.25, color_rgb, n_seg=16, layer=L_n,
                stroke="#0B1320", stroke_w=0.6, flat_color=True, side=side)
    sc.add_disk(x, y, z_n + side * 0.02, r_mm * 0.62, BLANCO, n_seg=14, layer=L_n + 0.1,
                stroke=None, flat_color=True, side=side)


# =============================================================================
# Primitivas 2D Pillow (>= 7,0 pt estricto)
# =============================================================================
def pill(d, x, y, texto, color, tam=T_PILL, anchor="lm", border=BLANCO, bw=2, px=10, py=5):
    tam = max(tam, MIN_USED_PX)
    f = fuente(tam, True)
    bb = d.textbbox((0, 0), texto, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 2 * px, th + 2 * py
    if anchor == "lm":
        x0, y0 = x, y - h // 2
    elif anchor == "rm":
        x0, y0 = x - w, y - h // 2
    elif anchor == "c":
        x0, y0 = x - w // 2, y - h // 2
    else:
        x0, y0 = x, y - h // 2
    d.rounded_rectangle((x0 - bw, y0 - bw, x0 + w + bw, y0 + h + bw), radius=7, fill=border)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=5, fill=color)
    d.text((x0 + px - bb[0], y0 + py - bb[1]), texto, font=f, fill=BLANCO)
    return (x0, y0, x0 + w, y0 + h)


def aro_2d(d, pt, color, r=12, w=3, square=False):
    x, y = pt
    col_in = BLANCO if color == MASA else color
    if square:
        d.rectangle((x - r - 2, y - r - 2, x + r + 2, y + r + 2), outline=BLANCO, width=w + 2)
        d.rectangle((x - r, y - r, x + r, y + r), outline=col_in, width=w)
    else:
        d.ellipse((x - r - 2, y - r - 2, x + r + 2, y + r + 2), outline=BLANCO, width=w + 2)
        d.ellipse((x - r, y - r, x + r, y + r), outline=col_in, width=w)


def leader_2d(d, p0, p1, color, w=3, dot=False):
    d.line([p0, p1], fill=BLANCO, width=w + 3)
    d.line([p0, p1], fill=color, width=w)
    if dot:
        r = 6
        d.ellipse((p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r), fill=BLANCO, outline=color, width=3)


def tarjeta_bus(d, x, y, w, titulo, color, filas):
    row_h = 37
    hdr_h = 46
    h = hdr_h + row_h * len(filas) + 18
    d.rounded_rectangle((x, y, x + w, y + h), radius=12, fill=CARD_BG, outline=color, width=3)
    d.rounded_rectangle((x, y, x + w, y + hdr_h), radius=12, fill=color)
    d.rectangle((x, y + hdr_h - 16, x + w, y + hdr_h), fill=color)
    d.text((x + 16, y + hdr_h // 2), titulo, font=fuente(T_CARD_H, True), fill=BLANCO, anchor="lm")
    ft_b = fuente(T_CARD_B, True)
    ft_r = fuente(T_CARD_B, False)
    yy = y + hdr_h + 12
    for clave, desc in filas:
        d.text((x + 16, yy), clave, font=ft_b, fill=NAVY, anchor="lt")
        bb = d.textbbox((0, 0), clave, font=ft_b)
        d.text((x + 22 + (bb[2] - bb[0]), yy), desc, font=ft_r, fill=INK_TXT, anchor="lt")
        yy += row_h
    return y + h + 18


def header(d, titulo, subtitulo=None):
    d.text((CANVAS_W // 2, 34), titulo, font=fuente(T_TITLE, True), fill=NAVY, anchor="mm")
    if subtitulo:
        d.text((CANVAS_W // 2, 74), subtitulo, font=fuente(T_SUB, False), fill=(86, 100, 120), anchor="mm")


def P_fn(sc, ox, oy, z_surf):
    def _p(xy):
        px, py = sc.project_point((xy[0], xy[1], z_surf))
        return (int(round(px + ox)), int(round(py + oy)))
    return _p


def col_column(d, x, ys, items, anchor="rm", pin_pts=None):
    """Dibuja una columna ordenada de pastillas >= 7,1 pt con guías opcionales."""
    for i, ((txt, col), ty) in enumerate(zip(items, ys)):
        if pin_pts is not None:
            pt = pin_pts[i]
            aro_2d(d, pt, col, r=11)
            lx = x + (10 if anchor == "rm" else -10)
            leader_2d(d, pt, (lx, ty), col, w=2)
        pill(d, x, ty, txt, col, tam=T_PILL, anchor=anchor, px=10, py=5)


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a, b, p, eps=1e-6):
    return (min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps and
            min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps)


def _segs_cross(a, b, c, d, eps=1e-3):
    """True si los segmentos cerrados ab y cd se cruzan o solapan (salvo extremo compartido)."""
    def same(p, q):
        return abs(p[0] - q[0]) < eps and abs(p[1] - q[1]) < eps
    if same(a, c) or same(a, d) or same(b, c) or same(b, d):
        return False
    o1 = _orient(a, b, c)
    o2 = _orient(a, b, d)
    o3 = _orient(c, d, a)
    o4 = _orient(c, d, b)
    if (o1 > eps and o2 < -eps or o1 < -eps and o2 > eps) and (o3 > eps and o4 < -eps or o3 < -eps and o4 > eps):
        return True
    if abs(o1) <= eps and _on_segment(a, b, c, eps):
        return True
    if abs(o2) <= eps and _on_segment(a, b, d, eps):
        return True
    if abs(o3) <= eps and _on_segment(c, d, a, eps):
        return True
    if abs(o4) <= eps and _on_segment(c, d, b, eps):
        return True
    return False


def assert_no_crossings(segments, fig_name):
    """Verifica geométricamente que ningún par de líneas guía se cruce."""
    crossings = []
    n = len(segments)
    for i in range(n):
        p0, p1, lbl_i, gid_i = segments[i]
        for j in range(i + 1, n):
            q0, q1, lbl_j, gid_j = segments[j]
            if gid_i == gid_j:
                continue
            if _segs_cross(p0, p1, q0, q1):
                crossings.append((lbl_i, lbl_j))
    if crossings:
        msg = "\n".join(f"    ✗ {a}  ×  {b}" for a, b in crossings[:15])
        raise AssertionError(f"[{fig_name}] {len(crossings)} cruce(s) de líneas:\n{msg}")


def _rect_intersects_seg(rect, p0, p1, pad=1):
    x0, y0, x1, y1 = rect[0] - pad, rect[1] - pad, rect[2] + pad, rect[3] + pad
    if (x0 <= p0[0] <= x1 and y0 <= p0[1] <= y1) or (x0 <= p1[0] <= x1 and y0 <= p1[1] <= y1):
        return True
    edges = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
             ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    return any(_segs_cross(p0, p1, ea, eb) for ea, eb in edges)


def _pill_size(d, texto, tam=T_PILL, px=9, py=4):
    tam = max(tam, MIN_USED_PX)
    f = fuente(tam, True)
    bb = d.textbbox((0, 0), texto, font=f)
    return (bb[2] - bb[0] + 2 * px, bb[3] - bb[1] + 2 * py)


def _draw_side_row(d, items, y_row, x_min, x_max, segments, rects, gid_start, dir_y,
                   px=9, py=4, tam=T_PILL):
    """Distribuye pastillas en una fila horizontal (TOP o BOTTOM) respetando su orden x."""
    if not items:
        return gid_start
    items_sorted = sorted(items, key=lambda it: it["pt"][0])
    widths = [_pill_size(d, it["txt"], tam=tam, px=px, py=py)[0] for it in items_sorted]
    gap = 18
    total_w = sum(widths) + gap * (len(items_sorted) - 1)
    avail = x_max - x_min
    if total_w > avail:
        # compactar gap si es preciso
        gap = max(8, (avail - sum(widths)) // max(1, len(items_sorted) - 1))
        total_w = sum(widths) + gap * (len(items_sorted) - 1)
    # Posicionar centrando cada pastilla cerca de su pin x, luego resolver colisiones
    centers = [it["pt"][0] for it in items_sorted]
    xs = [c - w / 2 for c, w in zip(centers, widths)]
    # Forward pass
    for i in range(len(xs)):
        if i == 0:
            xs[i] = max(x_min, xs[i])
        else:
            xs[i] = max(xs[i], xs[i - 1] + widths[i - 1] + gap)
    # Backward pass if overflow
    overflow = xs[-1] + widths[-1] - x_max
    if overflow > 0:
        xs[-1] -= overflow
        for i in range(len(xs) - 2, -1, -1):
            xs[i] = min(xs[i], xs[i + 1] - widths[i] - gap)
    # If left underflow, pack left-to-right
    if xs[0] < x_min:
        cur = x_min
        for i in range(len(xs)):
            xs[i] = cur
            cur += widths[i] + gap

    gid = gid_start
    for it, x0, w in zip(items_sorted, xs, widths):
        cx = int(round(x0 + w / 2))
        ph = _pill_size(d, it["txt"], tam=tam, px=px, py=py)[1]
        y_edge = y_row + (ph // 2 + 2 if dir_y > 0 else -(ph // 2 + 2))
        pt = it["pt"]
        aro_2d(d, pt, it["col"], r=10, square=it["sq"])
        leader_2d(d, pt, (cx, y_edge), it["col"], w=2, dot=True)
        r = pill(d, cx, y_row, it["txt"], it["col"], tam=tam, anchor="c", px=px, py=py)
        segments.append((pt, (cx, y_edge), it["txt"], gid))
        rects.append((r, it["txt"], gid))
        gid += 1
    return gid


def _draw_side_col(d, items, x_anchor, anchor, y_min, y_max, segments, rects, gid_start,
                   px=9, py=4, tam=T_PILL, rail_offset=10, elbow=False, keep_order=False):
    """Distribuye pastillas en columna vertical (LEFT o RIGHT) ordenadas por y o en orden dado."""
    if not items:
        return gid_start
    items_sorted = list(items) if keep_order else sorted(items, key=lambda it: (it["pt"][1], it["pt"][0]))
    n = len(items_sorted)
    if n == 1:
        ys = [(y_min + y_max) // 2]
    else:
        ys = [int(round(y_min + i * (y_max - y_min) / (n - 1))) for i in range(n)]
    lx = x_anchor + (rail_offset if anchor == "rm" else -rail_offset)
    gid = gid_start
    for it, ty in zip(items_sorted, ys):
        pt = it["pt"]
        aro_2d(d, pt, it["col"], r=10, square=it["sq"])
        if elbow:
            ex = lx + (95 if anchor == "rm" else -95)
            if (anchor == "rm" and ex > pt[0]) or (anchor == "lm" and ex < pt[0]):
                ex = pt[0]
            leader_2d(d, pt, (ex, pt[1]), it["col"], w=2, dot=True)
            leader_2d(d, (ex, pt[1]), (lx, ty), it["col"], w=2, dot=False)
            segments.append((pt, (ex, pt[1]), it["txt"], gid))
            segments.append(((ex, pt[1]), (lx, ty), it["txt"], gid))
        else:
            leader_2d(d, pt, (lx, ty), it["col"], w=2, dot=True)
            segments.append((pt, (lx, ty), it["txt"], gid))
        r = pill(d, x_anchor, ty, it["txt"], it["col"], tam=tam, anchor=anchor, px=px, py=py)
        rects.append((r, it["txt"], gid))
        gid += 1
    return gid


def route_four_sides(d, P, left_specs, right_specs, top_specs, bottom_specs, fig_name,
                     y_col_min=156, y_col_max=1480, x_left=742, x_right=1908,
                     y_top=144, y_bot=1538, x_row_min=44, x_row_max=2606,
                     elbow_lr=False, keep_left_order=False, keep_right_order=False):
    def wrap(specs):
        return [{"pt": P(xy), "txt": txt, "col": col, "sq": sq} for xy, txt, col, sq in specs]

    segments, rects = [], []
    gid = 0
    gid = _draw_side_col(d, wrap(left_specs), x_left, "rm", y_col_min, y_col_max,
                         segments, rects, gid, rail_offset=10, elbow=elbow_lr, keep_order=keep_left_order)
    gid = _draw_side_col(d, wrap(right_specs), x_right, "lm", y_col_min, y_col_max,
                         segments, rects, gid, rail_offset=10, elbow=elbow_lr, keep_order=keep_right_order)
    gid = _draw_side_row(d, wrap(top_specs), y_top, x_row_min, x_row_max,
                         segments, rects, gid, dir_y=+1)
    gid = _draw_side_row(d, wrap(bottom_specs), y_bot, x_row_min, x_row_max,
                         segments, rects, gid, dir_y=-1)
    assert_no_crossings(segments, fig_name)
    for i in range(len(rects)):
        ri, li, _ = rects[i]
        for j in range(i + 1, len(rects)):
            rj, lj, _ = rects[j]
            if not (ri[2] + 4 < rj[0] or rj[2] + 4 < ri[0] or ri[3] + 4 < rj[1] or rj[3] + 4 < ri[1]):
                raise AssertionError(f"[{fig_name}] Solape entre pastillas: {li!r} y {lj!r}")
    for p0, p1, slbl, sgid in segments:
        for r, rlbl, rgid in rects:
            if sgid == rgid:
                continue
            if _rect_intersects_seg(r, p0, p1, pad=0):
                raise AssertionError(f"[{fig_name}] Guía {slbl!r} atraviesa pastilla {rlbl!r}")
    return len(segments)


def _draw_sh1_card(d, x0, y0, w):
    """Tarjeta lateral nítida para los 24 pines + A4/A5 de S3 · SH1 (Pro Mini), >= 7,0 pt."""
    hdr_h = 46
    row_h = 42
    filas = [
        ("1  D10", "NSS U1", RADIO,    "1  D9",  "SERIE1.1", EXP),
        ("2  D11", "MOSI",   SPI,      "2  D8",  "SERIE1.2", EXP),
        ("3  D12", "MISO",   SPI,      "3  D7",  "libre",    LIBRE),
        ("4  D13", "SCK",    SPI,      "4  D6",  "+ BZ1",    SAT),
        ("5  A0",  "libre",  LIBRE,    "5  D5",  "¡RST!",    AVISO),
        ("6  A1",  "RGB B",  EXP,      "6  D4",  "CS SD",    SAT),
        ("7  A2",  "RGB G",  EXP,      "7  D3",  "RST U1",   RADIO),
        ("8  A3",  "RGB R",  EXP,      "8  D2",  "INT MPU",  I2C),
        ("9  VCC", "3,3 V",  ALIM,     "9  GND", "masa",     MASA),
        ("10 RST", "CPU",    UART,     "10 RST", "↔ D5!",    AVISO),
        ("11 GND", "masa",   MASA,     "11 RXI", "TXD P1.3", UART),
        ("12 RAW", "sin uso",LIBRE,    "12 TXO", "RXD P1.2", UART),
    ]
    h = hdr_h + 38 + row_h * len(filas) + 96
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=12, fill=CARD_BG, outline=RADIO, width=3)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + hdr_h), radius=12, fill=RADIO)
    d.rectangle((x0, y0 + hdr_h - 14, x0 + w, y0 + hdr_h), fill=RADIO)
    d.text((x0 + w // 2, y0 + hdr_h // 2), "S3 · SH1 (Pro Mini 3,3 V / 8 MHz)",
           font=fuente(T_CARD_H, True), fill=BLANCO, anchor="mm")
    col_mid = x0 + w // 2
    d.text((x0 + w // 4, y0 + hdr_h + 20), "FILA IZQUIERDA", font=fuente(T_CARD_B, True), fill=NAVY, anchor="mm")
    d.text((col_mid + w // 4, y0 + hdr_h + 20), "FILA DERECHA", font=fuente(T_CARD_B, True), fill=NAVY, anchor="mm")
    d.line([(col_mid, y0 + hdr_h + 4), (col_mid, y0 + hdr_h + 36 + row_h * len(filas))], fill=(204, 218, 232), width=2)
    ft = fuente(T_CARD_B, False)
    yy = y0 + hdr_h + 38
    for lpin, ldst, lcol, rpin, rdst, rcol in filas:
        pill(d, x0 + 12, yy + row_h // 2, lpin, lcol, tam=T_CARD_B, anchor="lm", px=6, py=3, bw=1)
        d.text((x0 + 168, yy + row_h // 2), ldst, font=ft, fill=INK_TXT, anchor="lm")
        pill(d, col_mid + 12, yy + row_h // 2, rpin, rcol, tam=T_CARD_B, anchor="lm", px=6, py=3, bw=1)
        d.text((col_mid + 168, yy + row_h // 2), rdst, font=ft, fill=INK_TXT, anchor="lm")
        yy += row_h
    d.line([(x0 + 14, yy + 6), (x0 + w - 14, yy + 6)], fill=(204, 218, 232), width=2)
    pill(d, x0 + 18, yy + 44, "A4 SDA", I2C, tam=T_CARD_B, anchor="lm", px=10, py=4, bw=1)
    pill(d, x0 + 165, yy + 44, "A5 SCL", I2C, tam=T_CARD_B, anchor="lm", px=10, py=4, bw=1)
    d.text((x0 + 310, yy + 44), "par inf. → BMP + MPU", font=ft, fill=INK_TXT, anchor="lm")


# =============================================================================
# 1. redonda_a.png — Modelo 3D Cara A + patillaje completo S1–S12 (>= 7,0 pt, 0 cruces)
# =============================================================================
def gen_redonda_a():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA REDONDA SATÉLITE (2250789A-Y8-201103) · CARA A — Modelo 3D S1–S12",
           "Numeración completa pin a pin sin cruces · Detalle de los 24 pines + A4/A5 de S3 · SH1 a la derecha")

    sc = Scene3D(azim_deg=-3.0, elev_deg=79.0, width=1080, height=1080, auto_fit=True, margin_frac=0.04)
    draw_placa_redonda(sc, t=REDONDA_T)
    im = render_scene_rgba(sc, bg="#FFFFFF")
    ox, oy = 435, 270
    out.paste(im.convert("RGB"), (ox, oy))
    P = P_fn(sc, ox, oy, REDONDA_T)

    top_specs = [
        ((REDONDA_ANT1[0], REDONDA_ANT1[1] + 3.4), "S1 · ANT1: GND lateral", MASA, True),
        (REDONDA_SERIE1[3], "S6 · SERIE1: D9□, D8, VCC, GND", EXP, True),
    ]
    bottom_specs = [
        (REDONDA_RGB[0],    "S12 · RGB (1□R, 2GND, G, B)", EXP, True),
        (REDONDA_P1[2],     "S5 · P1: 6:GND 5:CTS 4:VCC 3:TX 2:RX", UART, False),
        (REDONDA_P1[5],     "S5 · P1.1□ / F6 ¡DTR=GND!", AVISO, True),
        (REDONDA_SW1_CTR,   "S9 · SW1 (cara B)", ALIM, False),
        (REDONDA_J1[1],     "S10 · J1 +BAT□ / −GND", ALIM, True),
    ]
    left_specs = [
        (REDONDA_ANT1,  "S1 · ANT1: ANT (→ U1 b2)", ANT, True),
        (REDONDA_SD[0], "S2 · SD 1:GND□ (cara B)", MASA, True),
        (REDONDA_SD[1], "S2 · SD 2:VCC 3,3V", ALIM, False),
        (REDONDA_SD[2], "S2 · SD 3:MISO (D12)", SPI, False),
        (REDONDA_SD[3], "S2 · SD 4:MOSI (D11)", SPI, False),
        (REDONDA_SD[4], "S2 · SD 5:SCK (D13)", SPI, False),
        (REDONDA_SD[5], "S2 · SD 6:CS (D4)", SAT, False),
    ]
    right_specs = [
        (REDONDA_MPU[0], "S8 · MPU 8:INT · D2", I2C, False),
        (REDONDA_BMP[2], "S7 · BMP 3:SCL · 4:SDA", I2C, False),
        (REDONDA_BMP[5], "S7 · BMP 1:VCC□ (abajo)", ALIM, True),
        (REDONDA_MPU[7], "S8 · MPU 1:VCC□ (cara B)", ALIM, True),
    ]
    # Verificar también que ninguna pastilla derecha invada la tarjeta S3 (x >= 1965)
    def _wrap_ra(specs):
        return [{"pt": P(xy), "txt": txt, "col": col, "sq": sq} for xy, txt, col, sq in specs]
    segs_ra, rects_ra = [], []
    gid = _draw_side_col(d, _wrap_ra(left_specs), 405, "rm", 380, 1140, segs_ra, rects_ra, 0)
    right_gid0 = gid
    gid = _draw_side_col(d, _wrap_ra(right_specs), 1525, "lm", 380, 1140, segs_ra, rects_ra, gid)
    right_gid1 = gid
    gid = _draw_side_row(d, _wrap_ra(top_specs), 144, 44, 1860, segs_ra, rects_ra, gid, dir_y=+1)
    gid = _draw_side_row(d, _wrap_ra(bottom_specs), 1538, 44, 1860, segs_ra, rects_ra, gid, dir_y=-1)
    assert_no_crossings(segs_ra, "redonda_a.png")
    for r, rlbl, rgid in rects_ra:
        if right_gid0 <= rgid < right_gid1 and r[2] > 1965:
            raise AssertionError(f"[redonda_a.png] Pastilla derecha {rlbl!r} invade tarjeta S3 (x2={r[2]} > 1965)")
    for i in range(len(rects_ra)):
        ri, li, _ = rects_ra[i]
        for j in range(i + 1, len(rects_ra)):
            rj, lj, _ = rects_ra[j]
            if not (ri[2] + 4 < rj[0] or rj[2] + 4 < ri[0] or ri[3] + 4 < rj[1] or rj[3] + 4 < ri[1]):
                raise AssertionError(f"[redonda_a.png] Solape entre pastillas: {li!r} y {lj!r}")
    for p0, p1, slbl, sgid in segs_ra:
        for r, rlbl, rgid in rects_ra:
            if sgid != rgid and _rect_intersects_seg(r, p0, p1, pad=0):
                raise AssertionError(f"[redonda_a.png] Guía {slbl!r} atraviesa pastilla {rlbl!r}")

    # Aros extra en pads clave de SH1, BZ1, J1 y tarjeta S3 · SH1 completa a la derecha
    for i, col in [(0, RADIO), (1, SPI), (2, SPI), (3, SPI), (5, EXP), (6, EXP), (7, EXP), (8, ALIM), (9, UART), (10, MASA)]:
        aro_2d(d, P(REDONDA_SH1_L[i]), col, r=8)
    for i, col in [(0, EXP), (1, EXP), (3, SAT), (4, AVISO), (5, SAT), (6, RADIO), (7, I2C), (9, AVISO), (10, UART), (11, UART)]:
        aro_2d(d, P(REDONDA_SH1_R[i]), col, r=8)
    aro_2d(d, P(REDONDA_SH1_I2C[0]), I2C, r=9); aro_2d(d, P(REDONDA_SH1_I2C[1]), I2C, r=9)
    aro_2d(d, P((-0.7, +0.8)), MASA, r=9); aro_2d(d, P((+3.2, +0.8)), SAT, r=9)
    aro_2d(d, P(REDONDA_J1[0]), MASA, r=9)
    pill(d, P((0, 0))[0], P((0, 12.8))[1], "S3 · SH1 (ver tabla →)", RADIO, tam=T_PILL, anchor="c")
    pill(d, P((+1.2, +3.6))[0], P((+1.2, +3.6))[1] - 32, "S4 · BZ1", SAT, tam=T_PILL, anchor="c")
    pill(d, P((-14.5, -13.0))[0], P((-14.5, -13.0))[1] - 26, "S11 R1–R3", EXP, tam=T_PILL, anchor="c")

    # Tarjeta derecha limpia con todos los pines de S3 · SH1 (>= 7,0 pt)
    _draw_sh1_card(d, 1985, 290, 640)
    # Notas compactas debajo de la tarjeta S3
    tarjeta_bus(d, 1985, 1020, 640, "Resumen de avisos (Cara A)", AVISO, [
        ("S4 · BZ1:", "pasivo en D6 → usar tone(6, f)"),
        ("D5 ↔ RST:", "pista en cobre → solo INPUT"),
        ("P1.1□/F6:", "a GND → dejar DTR fuera"),
        ("S7 · BMP:", "1:VCC□ abajo (no invertir)"),
    ])
    return save_out(out, "redonda_a.png")


# =============================================================================
# 2. redonda_b.png — Modelo 3D Cara B + U1 a1–a8/b1–b8, S2, S8 (>= 7,0 pt, 0 cruces)
# =============================================================================
def gen_redonda_b():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA REDONDA SATÉLITE (2250789A-Y8-201103) · CARA B — Modelo 3D S13 · U1",
           "Volteada en diagonal (borde derecho de cara A queda arriba) · 16 almenas RFM69HW")

    sc = Scene3D(azim_deg=-3.0, elev_deg=79.0, width=1080, height=1080, auto_fit=True, margin_frac=0.04)
    sc.push_tf(rz=-90.0, ry=180.0)
    draw_placa_redonda(sc, t=REDONDA_T)
    im = render_scene_rgba(sc, bg="#FFFFFF")
    ox, oy = (CANVAS_W - im.width) // 2, 270
    out.paste(im.convert("RGB"), (ox, oy))
    P = P_fn(sc, ox, oy, 0.0)

    ux, uy = REDONDA_U1_CTR
    U1_A = [(ux + 7.6, uy - 7.0 + 2.0 * i) for i in range(8)]
    U1_B = [(ux - 7.6, uy - 7.0 + 2.0 * i) for i in range(8)]
    B_MPU = list(reversed(REDONDA_MPU))
    B_SD  = list(reversed(REDONDA_SD))

    top_specs = [
        (REDONDA_J1[1],     "S10 · J1 +BAT□ / −GND", ALIM, True),
        (B_MPU[0],          "S8 · MPU 1:VCC□ (izq. B)", ALIM, True),
        (B_MPU[2],          "S8 · MPU 3:SCL (A5) · 4:SDA (A4)", I2C, False),
        (B_MPU[4],          "S8 · MPU 5:XCL · 6:XDA · 7:AD0", LIBRE, False),
        (B_MPU[7],          "S8 · MPU 8:INT (D2)", I2C, False),
        (REDONDA_SERIE1[3], "S6 · SERIE1 (D9□, D8, VCC, GND)", EXP, True),
    ]
    bottom_specs = [
        (B_SD[0],           "S2 · SD 6:CS (D4)", SAT, False),
        (B_SD[1],           "S2 · SD 5:SCK (D13)", SPI, False),
        (B_SD[2],           "S2 · SD 4:MOSI (D11)", SPI, False),
        (B_SD[3],           "S2 · SD 3:MISO (D12)", SPI, False),
        (B_SD[4],           "S2 · SD 2:VCC (3,3 V)", ALIM, False),
        (B_SD[5],           "S2 · SD 1:GND□", MASA, True),
        (REDONDA_ANT1,      "Vía ANT → S1 ANT1 (cara A)", ANT, True),
    ]
    left_specs = [
        (REDONDA_SW1_CTR,  "S9 · SW1 (BAT+ | VCC | OFF)", ALIM, False),
        (REDONDA_P1[5],    "S5 · P1.1□ / F6 ¡DTR=GND!", AVISO, True),
        (REDONDA_SH1_R[4], "¡Pista real D5 ↔ RST!", AVISO, False),
    ]
    # Ordenación geométrica estricta (b6..b0 todos bajo py=900 si y_col_min=480) → 0 cruces!
    right_specs = [
        (U1_A[0], "U1 a1 · 3,3V (← VCC)", ALIM, True),
        (U1_A[3], "U1 a2–a7 · DIO5–0 (NC / 0xFF)", LIBRE, True),
        (U1_A[7], "U1 a8 · RESET (← D3)", RADIO, True),
        (U1_B[6], "U1 b7 · NSS (D10) · b8 NC", RADIO, True),
        (U1_B[5], "U1 b6 · MOSI (D11)", SPI, True),
        (U1_B[4], "U1 b5 · MISO (D12)", SPI, True),
        (U1_B[3], "U1 b4 · SCK (D13)", SPI, True),
        (U1_B[1], "U1 b2 · ANT (→ S1 ANT1)", ANT, True),
        (U1_B[0], "U1 b1, b3 · GND", MASA, True),
    ]
    # Posicionar U1_A arriba (340..560) y U1_B abajo (940..1360) para 0 cruces garantizados
    def _wrap(specs):
        return [{"pt": P(xy), "txt": txt, "col": col, "sq": sq} for xy, txt, col, sq in specs]
    segs_rb, rects_rb = [], []
    gid = _draw_side_col(d, _wrap(left_specs), 728, "rm", 470, 1200, segs_rb, rects_rb, 0, keep_order=True)
    gid = _draw_side_col(d, _wrap(right_specs[:3]), 1922, "lm", 360, 560, segs_rb, rects_rb, gid, keep_order=True)
    gid = _draw_side_col(d, _wrap(right_specs[3:]), 1922, "lm", 920, 1260, segs_rb, rects_rb, gid, keep_order=True)
    gid = _draw_side_row(d, _wrap(top_specs), 144, 44, 2606, segs_rb, rects_rb, gid, dir_y=+1)
    gid = _draw_side_row(d, _wrap(bottom_specs), 1538, 44, 1890, segs_rb, rects_rb, gid, dir_y=-1)
    assert_no_crossings(segs_rb, "redonda_b.png")
    for i in range(len(rects_rb)):
        ri, li, _ = rects_rb[i]
        for j in range(i + 1, len(rects_rb)):
            rj, lj, _ = rects_rb[j]
            if not (ri[2] + 4 < rj[0] or rj[2] + 4 < ri[0] or ri[3] + 4 < rj[1] or rj[3] + 4 < ri[1]):
                raise AssertionError(f"[redonda_b.png] Solape: {li!r} y {lj!r}")
    for p0, p1, slbl, sgid in segs_rb:
        for r, rlbl, rgid in rects_rb:
            if sgid != rgid and _rect_intersects_seg(r, p0, p1, pad=0):
                raise AssertionError(f"[redonda_b.png] Guía {slbl!r} atraviesa pastilla {rlbl!r}")

    aro_2d(d, P(REDONDA_J1[0]), MASA, r=10)
    pill(d, P((ux, uy))[0], P((ux, uy))[1], "S13 · U1 (RFM69HW)", RADIO, tam=T_PILL, anchor="c")
    sc.pop_tf()
    return save_out(out, "redonda_b.png")


# =============================================================================
# 3. cuadrada_a.png — Modelo 3D Cara A + patillaje completo C1–C12 (>= 7,0 pt, 0 cruces)
# =============================================================================
def gen_cuadrada_a():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA CUADRADA ESTACIÓN (2250789A_Y6) · CARA A — Modelo 3D C1–C12",
           "Atención: C3 · SD_ADAPTER1 es SPI microSD (no FT232RL); el adaptador USB va en C4 · P1")

    sc = Scene3D(azim_deg=-3.0, elev_deg=79.0, width=1080, height=1080, auto_fit=True, margin_frac=0.04)
    draw_placa_cuadrada(sc, t=CUADRADA_T)
    im = render_scene_rgba(sc, bg="#FFFFFF")
    ox, oy = (CANVAS_W - im.width) // 2, 270
    out.paste(im.convert("RGB"), (ox, oy))
    P = P_fn(sc, ox, oy, CUADRADA_T)

    top_specs = [
        (CUADRADA_U1_L[0],  "C1 · U1 l1 RESET (← D3)", RADIO, True),
        (CUADRADA_U1_R[1],  "C1 · U1 r2 NSS (r1 NC)", RADIO, True),
        (CUADRADA_U1_R[3],  "C1 · U1 r3–r5 MOSI/MISO/SCK", SPI, True),
    ]
    bottom_specs = [
        (CUADRADA_SD[0],   "C3 · SD 1:GND□ · 2:VCC", MASA, True),
        (CUADRADA_SD[3],   "C3 · SD 3–5 SPI · 6:CS·D4", SAT, False),
        (CUADRADA_P1[2],   "C4 · P1: 6:GND 5:CTS 4:VCC TX/RX", UART, False),
        (CUADRADA_P1[5],   "C4 · P1.1□ / F6 ¡DTR=GND!", AVISO, True),
    ]
    left_specs = [
        (CUADRADA_U1_L[3],  "C1 · U1 l2–l7 DIO0–5 (NC)", LIBRE, True),
        (CUADRADA_U1_L[7],  "C1 · U1 l8 3,3V (← VCC)", ALIM, True),
        (CUADRADA_SH1_L[0], "C2 · SH1 izq.1 D10 (NSS)", RADIO, False),
        (CUADRADA_SH1_L[1], "C2 · SH1 izq.2 D11 (MOSI)", SPI, False),
        (CUADRADA_SH1_L[2], "C2 · SH1 izq.3 D12 (MISO)", SPI, False),
        (CUADRADA_SH1_L[3], "C2 · SH1 izq.4 D13 (SCK)", SPI, False),
        (CUADRADA_A03[2][2],"C12 · A0–A3 (□GND, VCC, sig)", EXP, False),
        (CUADRADA_SH1_L[5], "C2 · SH1 izq.5–8 A0–A3", EXP, False),
        (CUADRADA_SH1_L[8], "C2 · SH1 izq.9 VCC (3,3V)", ALIM, False),
        (CUADRADA_SH1_L[10],"C2 · SH1 izq.11 GND · 12 RAW", MASA, False),
    ]
    right_specs = [
        (CUADRADA_J1[0],    "C11 · J1 +BAT□ / −GND", ALIM, True),
        (CUADRADA_SW1[1][1],"C10 · SW1 (BAT+|VCC|OFF)", ALIM, False),
        (CUADRADA_SERIE1[3],"C9 · SERIE1 (D9□, D8, VCC, GND)", EXP, True),
        (CUADRADA_U1_R[6],  "C1 · U1 r7 ANT (r6,r8 GND)", ANT, True),
        (CUADRADA_MPU[0],   "C7 · MPU 8:INT·D2 (1:VCC abajo)", I2C, False),
        (CUADRADA_D6[1],    "C8 · D7/D6 · VCC · GND□", EXP, False),
        (CUADRADA_SH1_R[3], "C2 · SH1 der.1–4 D9–D6", EXP, False),
        (CUADRADA_SH1_R[4], "C2 · SH1 der.5 D5 ¡RST! (INPUT)", AVISO, False),
        (CUADRADA_SH1_R[5], "C2 · SH1 der.6 D4 (CS SD)", SAT, False),
        (CUADRADA_SH1_R[6], "C2 · SH1 der.7 D3 (RST U1)", RADIO, False),
        (CUADRADA_I2C1[0],  "C6 · I2C_1/2 (SDA,SCL,GND,VCC□)", I2C, False),
        (CUADRADA_BMP[5],   "C5 · J_BMP280 1:VCC□ (cara B)", ALIM, True),
    ]
    route_four_sides(d, P, left_specs, right_specs, top_specs, bottom_specs, "cuadrada_a.png",
                     y_col_min=360, y_col_max=1240, x_left=728, x_right=1922,
                     y_top=144, y_bot=1538, x_row_min=44, x_row_max=1880,
                     keep_left_order=True, keep_right_order=True)

    pill(d, P((CUADRADA_U1_CTR[0] - 2.0, CUADRADA_U1_CTR[1] - 4.5))[0],
         P((CUADRADA_U1_CTR[0] - 2.0, CUADRADA_U1_CTR[1] - 4.5))[1],
         "C1 · U1 (RFM69HW)", RADIO, tam=T_PILL, anchor="c")
    return save_out(out, "cuadrada_a.png")


# =============================================================================
# 4. cuadrada_b.png — Modelo 3D Cara B + C13 J_ANT1 y pista RESET (>= 7,0 pt, 0 cruces)
# =============================================================================
def gen_cuadrada_b():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA CUADRADA ESTACIÓN (2250789A_Y6) · CARA B — Modelo 3D C13 · J_ANT1",
           "Invertida verticalmente respecto a cara A · Pista real D3 → U1 l1 RESET y reversos")

    sc = Scene3D(azim_deg=-3.0, elev_deg=79.0, width=1080, height=1080, auto_fit=True, margin_frac=0.04)
    sc.push_tf(rx=180.0)
    draw_placa_cuadrada(sc, t=CUADRADA_T, b_upright_rx=True)
    im = render_scene_rgba(sc, bg="#FFFFFF")
    ox, oy = (CANVAS_W - im.width) // 2, 270
    out.paste(im.convert("RGB"), (ox, oy))
    P = P_fn(sc, ox, oy, 0.0)

    CB_MPU = list(reversed(CUADRADA_MPU))
    top_specs = [
        (CUADRADA_SD[0],   "C3 · SD 1:GND□ · 2:VCC", MASA, True),
        (CUADRADA_SD[3],   "C3 · SD 3–5 SPI · 6:CS·D4", SAT, False),
        (CUADRADA_P1[5],   "C4 · P1 (reverso, DTR=GND!)", AVISO, True),
        (CUADRADA_BMP[5],  "C5 · J_BMP280 (1:VCC□ dcha.)", ALIM, True),
    ]
    bottom_specs = [
        (CUADRADA_U1_L[0], "Vía U1 l1 RESET (← D3)", RADIO, True),
        (CUADRADA_JANT1,   "C13 · J_ANT1 ANT (→ U1 r7)", ANT, True),
        ((CUADRADA_JANT1[0] - 3.0, CUADRADA_JANT1[1] - 2.8), "C13 · J_ANT1 GND laterales", MASA, True),
    ]
    left_specs = [
        (CUADRADA_SH1_L[9], "C2 · SH1 izq. (SPI + D10)", SPI, False),
        (CUADRADA_A03[2][2],"C12 · A3–A0 (□GND, VCC, sig)", EXP, False),
    ]
    right_specs = [
        (CUADRADA_I2C2[0],  "C6 · I2C_2 (arriba) / I2C_1", I2C, False),
        (CB_MPU[0],         "C7 · MPU 1:VCC□ (arriba)", ALIM, True),
        (CB_MPU[2],         "C7 · MPU 3:SCL · 4:SDA", I2C, False),
        (CUADRADA_D6[1],    "C8 · D6 / D7", EXP, False),
        (CB_MPU[7],         "C7 · MPU 8:INT·D2 (abajo)", I2C, False),
        (CUADRADA_SERIE1[3],"C9 · SERIE1", EXP, True),
        (CUADRADA_SW1[1][1],"C10 · SW1", ALIM, False),
        (CUADRADA_J1[0],    "C11 · J1 +BAT□ / −GND", ALIM, True),
    ]
    route_four_sides(d, P, left_specs, right_specs, top_specs, bottom_specs, "cuadrada_b.png",
                     y_col_min=300, y_col_max=1340, x_left=728, x_right=1922,
                     y_top=144, y_bot=1538, x_row_min=44, x_row_max=2606,
                     keep_left_order=True, keep_right_order=True)

    sc.pop_tf()
    return save_out(out, "cuadrada_b.png")


# =============================================================================
# 5. mapa_redonda_a.png — Mapa 3D Cara A (2650 × 1620 px, tarjetas >= 7,1 pt)
# =============================================================================
def gen_mapa_redonda_a():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA REDONDA (2250789A-Y8-201103) · CARA SUPERIOR (A) — Mapa 3D",
           "Pistas trazadas en 3D sobre la PCB · Anillo luminoso = pin conectado · Punto blanco = bifurcación")

    sc = Scene3D(azim_deg=-3.0, elev_deg=78.0, width=1360, height=1360, auto_fit=True, margin_frac=0.04)
    draw_placa_redonda(sc, t=REDONDA_T)

    SH_I, SH_D, PROG, P1 = REDONDA_SH1_L, REDONDA_SH1_R, REDONDA_SH1_F, REDONDA_P1
    A4, A5 = REDONDA_SH1_I2C
    BZ_M, BZ_P = (-0.7, +0.8), (+3.2, +0.8)
    JBMP, MPU, SD = REDONDA_BMP, REDONDA_MPU, REDONDA_SD
    swx, swy = REDONDA_SW1_CTR
    SW_VCC, SW_BAT = (swx - 1.2, swy), (swx - 1.2, swy - 2.54)
    J1_GND, J1_BAT = REDONDA_J1
    ANT_C, SERIE, RGB, RES = REDONDA_ANT1, REDONDA_SERIE1, REDONDA_RGB, REDONDA_RES
    z = REDONDA_T

    y_gap_a1_a2 = (SH_I[5][1] + SH_I[6][1]) / 2.0
    y_gap_d3_d2 = (SH_D[6][1] + SH_D[7][1]) / 2.0
    y_gap_d2_g  = (SH_D[7][1] + SH_D[8][1]) / 2.0
    y_vcc_bus   = (SH_I[8][1] + SH_I[9][1]) / 2.0
    y_gap_p1    = (PROG[0][1] + P1[0][1]) / 2.0
    x_mid_r     = SH_D[0][0] + 3.0
    x_bmp_l     = JBMP[0][0] - 4.4
    x_bmp_r     = (JBMP[0][0] + MPU[0][0]) / 2.0

    # Alimentación 3,3 V
    x_jsw = (SW_BAT[0] + J1_BAT[0]) / 2.0
    trace_3d(sc, [J1_BAT, (x_jsw, J1_BAT[1]), (x_jsw, SW_BAT[1]), SW_BAT], z, +1, L_ALIM, 7.6)
    x_swl = SW_VCC[0] - 2.2
    trace_3d(sc, [SW_VCC, (x_swl, SW_VCC[1]), (x_swl, y_gap_p1), (PROG[2][0], y_gap_p1), PROG[2]], z, +1, L_ALIM, 7.6)
    trace_3d(sc, [P1[2], PROG[2]], z, +1, L_ALIM, 7.2)
    trace_3d(sc, [PROG[2], (PROG[2][0], SH_I[8][1]), SH_I[8]], z, +1, L_ALIM, 7.2, dashed=True)
    x_sdv = SD[1][0] + 5.2
    trace_3d(sc, [SH_I[8], (x_sdv, SH_I[8][1]), (x_sdv, SD[1][1]), SD[1]], z, +1, L_ALIM, 7.2)
    trace_3d(sc, [SH_I[8], (SH_I[8][0] + 1.8, SH_I[8][1]), (SH_I[8][0] + 1.8, y_vcc_bus),
                  (JBMP[5][0], y_vcc_bus), JBMP[5]], z, +1, L_ALIM, 7.2)
    trace_3d(sc, [JBMP[5], (x_bmp_r, JBMP[5][1]), (x_bmp_r, MPU[7][1]), MPU[7]], z, +1, L_ALIM, 7.2)
    trace_3d(sc, [(x_bmp_l, y_vcc_bus), (x_bmp_l, SERIE[1][1] - 1.9), (SERIE[1][0], SERIE[1][1] - 1.9), SERIE[1]], z, +1, L_ALIM, 6.2)

    # Ampliación: SERIE1 + LED RGB pasando por zona de R1–R3 (S11)
    trace_3d(sc, [SH_D[0], (SERIE[3][0], SH_D[0][1]), SERIE[3]], z, +1, L_EXP, 6.2)
    trace_3d(sc, [SH_D[1], (SERIE[2][0], SH_D[1][1]), SERIE[2]], z, +1, L_EXP, 6.2)
    # R1(A3->R), R3(A2->G), R2(A1->B) usando los pads reales de REDONDA_RES
    rmap = {name: ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0) for name, p0, p1 in RES}
    r1, r3, r2 = rmap["R1"], rmap["R3"], rmap["R2"]
    trace_3d(sc, [SH_I[7], (r1[0], SH_I[7][1]), r1, (r1[0], RGB[0][1]), RGB[0]], z, +1, L_EXP, 5.4)
    trace_3d(sc, [SH_I[6], (r3[0], SH_I[6][1]), r3, (r3[0], RGB[2][1]), RGB[2]], z, +1, L_EXP, 5.4)
    trace_3d(sc, [SH_I[5], (r2[0], SH_I[5][1]), r2, (r2[0], RGB[3][1]), RGB[3]], z, +1, L_EXP, 5.4)

    # Bus SPI
    trace_3d(sc, [SH_I[1], (SH_I[0][0] - 4.8, SH_I[1][1]), (SH_I[0][0] - 4.8, SD[3][1]), SD[3]], z, +1, L_SPI, 7.6)
    trace_3d(sc, [SH_I[2], (SH_I[0][0] - 6.4, SH_I[2][1]), (SH_I[0][0] - 6.4, SD[2][1]), SD[2]], z, +1, L_SPI, 7.6)
    trace_3d(sc, [SH_I[3], (SH_I[0][0] - 3.4, SH_I[3][1]), (SH_I[0][0] - 3.4, SD[4][1]), SD[4]], z, +1, L_SPI, 7.6)

    # Radio (D10 -> vía U1 b7, D3 -> vía unificada VIA_D3_RED -> U1 a8)
    via_d10 = (SH_I[0][0] - 2.8, SH_I[0][1] + 2.4)
    trace_3d(sc, [SH_I[0], (via_d10[0], SH_I[0][1]), via_d10], z, +1, L_RADIO, 7.6)
    trace_3d(sc, [SH_D[6], (SH_D[0][0] - 2.4, SH_D[6][1]), (SH_D[0][0] - 2.4, VIA_D3_RED[1]), VIA_D3_RED], z, +1, L_RADIO, 7.6)

    # Zumbador + SD CS
    trace_3d(sc, [SH_D[3], BZ_P], z, +1, L_SAT, 7.6)
    trace_3d(sc, [SH_D[5], (SH_D[0][0] - 1.6, SH_D[5][1]), (SH_D[0][0] - 1.6, y_gap_a1_a2),
                  (SD[5][0] + 2.6, y_gap_a1_a2), (SD[5][0] + 2.6, SD[5][1]), SD[5]], z, +1, L_SAT, 7.6)

    # Bus I2C + MPU INT
    x_ia, x_ib = x_mid_r + 1.5, x_mid_r + 2.8
    trace_3d(sc, [A4, (SH_D[0][0] - 2.2, A4[1]), (SH_D[0][0] - 2.2, y_gap_d3_d2), (x_ia, y_gap_d3_d2),
                  (x_ia, JBMP[2][1]), JBMP[2], (x_bmp_r - 0.6, JBMP[2][1]), (x_bmp_r - 0.6, MPU[4][1]), MPU[4]], z, +1, L_I2C, 7.2)
    trace_3d(sc, [A5, (SH_D[0][0] - 2.2, A5[1]), (SH_D[0][0] - 2.2, y_gap_d2_g), (x_ib, y_gap_d2_g),
                  (x_ib, JBMP[3][1]), JBMP[3], (x_bmp_r + 0.6, JBMP[3][1]), (x_bmp_r + 0.6, MPU[5][1]), MPU[5]], z, +1, L_I2C, 7.2)
    trace_3d(sc, [SH_D[7], (x_mid_r, SH_D[7][1]), (x_mid_r, MPU[0][1]), MPU[0]], z, +1, L_I2C, 7.2)

    # UART P1
    trace_3d(sc, [P1[3], PROG[3]], z, +1, L_UART, 7.2)
    trace_3d(sc, [P1[4], PROG[4]], z, +1, L_UART, 7.2)

    # Avisos críticos
    trace_3d(sc, [SH_D[4], (SH_D[0][0] + 1.5, SH_D[4][1]), (SH_D[0][0] + 1.5, SH_D[9][1]), SH_D[9]], z, +1, L_AVISO, 7.8, dashed=True)
    trace_3d(sc, [P1[5], PROG[5]], z, +1, L_AVISO, 7.8)

    node_3d(sc, (x_bmp_l, y_vcc_bus), z, +1, ALIM)
    node_3d(sc, (PROG[2][0], y_gap_p1), z, +1, ALIM)
    for i, col in [(0, RADIO), (1, SPI), (2, SPI), (3, SPI), (5, EXP), (6, EXP), (7, EXP), (8, ALIM), (9, UART), (10, MASA)]:
        pad_ring_3d(sc, SH_I[i], z, +1, col)
    for i, col in [(0, EXP), (1, EXP), (3, SAT), (4, AVISO), (5, SAT), (6, RADIO), (7, I2C), (8, MASA), (9, AVISO), (10, UART), (11, UART)]:
        pad_ring_3d(sc, SH_D[i], z, +1, col)
    pad_ring_3d(sc, A4, z, +1, I2C); pad_ring_3d(sc, A5, z, +1, I2C)
    pad_ring_3d(sc, BZ_M, z, +1, MASA); pad_ring_3d(sc, BZ_P, z, +1, SAT)
    for i, col in [(0, MASA), (1, ALIM), (2, SPI), (3, SPI), (4, SPI), (5, SAT)]:
        pad_ring_3d(sc, SD[i], z, +1, col, square=(i == 0))
    for i, col in [(2, I2C), (3, I2C), (4, MASA), (5, ALIM)]:
        pad_ring_3d(sc, JBMP[i], z, +1, col, square=(i == 5))
    for i, col in [(0, I2C), (4, I2C), (5, I2C), (6, MASA), (7, ALIM)]:
        pad_ring_3d(sc, MPU[i], z, +1, col, square=(i == 7))
    for i, col in [(0, MASA), (1, MASA), (2, ALIM), (3, UART), (4, UART), (5, AVISO)]:
        pad_ring_3d(sc, P1[i], z, +1, col, r_mm=1.12, square=(i == 5))
        pad_ring_3d(sc, PROG[i], z, +1, col, r_mm=1.08)
    for i, col in [(0, MASA), (1, ALIM), (2, EXP), (3, EXP)]:
        pad_ring_3d(sc, SERIE[i], z, +1, col, r_mm=1.10, square=(i == 3))
    for i, col in [(0, EXP), (1, MASA), (2, EXP), (3, EXP)]:
        pad_ring_3d(sc, RGB[i], z, +1, col, r_mm=1.05, square=(i == 0))
    pad_ring_3d(sc, J1_BAT, z, +1, ALIM, square=True); pad_ring_3d(sc, J1_GND, z, +1, MASA)
    pad_ring_3d(sc, SW_BAT, z, +1, ALIM, r_mm=1.05); pad_ring_3d(sc, SW_VCC, z, +1, ALIM, r_mm=1.05)
    pad_ring_3d(sc, ANT_C, z, +1, ANT, r_mm=1.6, square=True)
    pad_ring_3d(sc, via_d10, z, +1, RADIO, r_mm=0.95)
    pad_ring_3d(sc, VIA_D3_RED, z, +1, RADIO, r_mm=0.95)

    im = render_scene_rgba(sc, bg=None)
    ox, oy = (CANVAS_W - im.width) // 2, 130
    out.paste(im, (ox, oy), im)
    P = P_fn(sc, ox, oy, z)

    pill(d, P(ANT_C)[0], P(ANT_C)[1] - 54, "S1 · ANT1 (→U1 b2)", ANT, tam=T_TAG, anchor="c")
    pill(d, P(P1[5])[0], P(P1[5])[1] + 54, "P1.1/F6 DTR=GND!", AVISO, tam=T_TAG, anchor="c")

    # Tarjetas laterales anchas y legibles (>= 7,1 pt)
    yL = 138
    yL = tarjeta_bus(d, 22, yL, 610, "S1 · ANT1 y S13 · U1 (Radio)", RADIO, [
        ("D10", "↔ U1 b7 (NSS radio, cara B)"),
        ("D3 ", "↔ vía BZ1 ↔ U1 a8 (RESET)"),
        ("ANT", "↔ vía ↔ U1 b2 (hilo 17,3 cm)"),
    ])
    yL = tarjeta_bus(d, 22, yL, 610, "Bus SPI (S3 ↔ S2 / S13)", SPI, [
        ("D13", "SCK (U1 b4 + HW-125 pin 5)"),
        ("D12", "MISO (U1 b5 + HW-125 pin 3)"),
        ("D11", "MOSI (U1 b6 + HW-125 pin 4)"),
        ("D4 ", "CS microSD (HW-125 pin 6)"),
    ])
    yL = tarjeta_bus(d, 22, yL, 610, "S11–S12 · LED RGB", EXP, [
        ("A3", "→ R1 → 1□ (R) · 2: GND"),
        ("A2", "→ R3 → 3 (G)"),
        ("A1", "→ R2 → 4 (B)"),
    ])
    tarjeta_bus(d, 22, yL, 610, "¡AVISOS CRÍTICOS!", AVISO, [
        ("D5 ↔ RST:", "pista cobre (solo INPUT)"),
        ("DTR=GND: ", "P1.1 y F6 (dejar fuera)"),
    ])

    xR, yR = CANVAS_W - 632, 138
    yR = tarjeta_bus(d, xR, yR, 610, "S7 · BMP280 + S8 · MPU (I2C)", I2C, [
        ("A4 SDA", "↔ BMP pin 4 + MPU pin 4"),
        ("A5 SCL", "↔ BMP pin 3 + MPU pin 3"),
        ("D2 INT", "↔ MPU pin 8 (LOW reposo)"),
        ("1:VCC ", "abajo en ambos (≈ 3,2 kΩ)"),
    ])
    yR = tarjeta_bus(d, xR, yR, 610, "S4 · BZ1 y S6 · SERIE1", SAT, [
        ("+ D6 ", "BZ1 derecho (pasivo, tone)"),
        ("− GND", "BZ1 izquierdo"),
        ("D9/D8", "SERIE1 pines 1□ y 2"),
    ])
    yR = tarjeta_bus(d, xR, yR, 610, "Alimentación 3,3 V", ALIM, [
        ("J1 +□ ", "→ SW1 → F3 VCC (o P1.4)"),
        ("F3→9  ", "puente interno Pro Mini"),
        ("izq. 9", "→ U1 a1, SD, BMP, MPU"),
    ])
    tarjeta_bus(d, xR, yR, 610, "S5 · P1 (FT232RL 3,3 V)", UART, [
        ("P1.3 ", "TXD → F4 RXI"),
        ("P1.2 ", "RXD ← F5 TXO"),
        ("P1.1□", "DTR=GND! (no insertar)"),
    ])
    return save_out(out, "mapa_redonda_a.png")


# =============================================================================
# 6. mapa_redonda_b.png — Mapa 3D Cara B (2650 × 1620 px, tarjetas >= 7,1 pt)
# =============================================================================
def gen_mapa_redonda_b():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA REDONDA (2250789A-Y8-201103) · CARA INFERIOR (B) — Pistas 3D reales",
           "Vía D3→a8 unificada con cara A · Pista D5 ↔ RST real · S13 · U1, S2 y S8")

    sc = Scene3D(azim_deg=-3.0, elev_deg=78.0, width=1360, height=1360, auto_fit=True, margin_frac=0.04)
    sc.push_tf(rz=-90.0, ry=180.0)
    draw_placa_redonda(sc, t=REDONDA_T)

    ux, uy = REDONDA_U1_CTR
    U1_A = [(ux + 7.6, uy - 7.0 + 2.0 * i) for i in range(8)]
    U1_B = [(ux - 7.6, uy - 7.0 + 2.0 * i) for i in range(8)]
    SH_TOP = list(reversed(REDONDA_SH1_R))
    SH_BOT = list(reversed(REDONDA_SH1_L))
    B_MPU  = list(reversed(REDONDA_MPU))
    B_SD   = list(reversed(REDONDA_SD))
    B_F3   = REDONDA_SH1_F[2]
    B_A4, B_A5 = REDONDA_SH1_I2C
    B_J1_GND, B_J1_BAT = REDONDA_J1
    swx, swy = REDONDA_SW1_CTR
    B_SW_BAT, B_SW_VCC = (swx - 1.2, swy - 2.54), (swx - 1.2, swy)
    # Vía de antena separada del pad ANT1 (≈ 8 mm hacia U1 b2)
    VIA_ANT = (REDONDA_ANT1[0] + 8.0, REDONDA_ANT1[1])
    z = 0.0

    y_gap_top_2_3 = (SH_TOP[2][1] + SH_TOP[3][1]) / 2.0
    y_gap_top_3_4 = (SH_TOP[3][1] + SH_TOP[4][1]) / 2.0
    y_gap_bot_6_7 = (SH_BOT[6][1] + SH_BOT[7][1]) / 2.0
    x_top_ch = SH_TOP[0][0] - 2.2
    x_spi0   = SH_BOT[8][0] - 5.2

    # Pista real D5 <-> RST (misma cara B)
    trace_3d(sc, [SH_TOP[7], (x_top_ch, SH_TOP[7][1]), (x_top_ch, SH_TOP[2][1]), SH_TOP[2]], z, -1, L_AVISO, 8.2, dashed=True)
    # Radio RESET (U1 a8 -> VIA_D3_RED -> D3) y NSS (U1 b7 -> D10)
    trace_3d(sc, [U1_A[7], (U1_A[7][0] - 3.2, U1_A[7][1]), (VIA_D3_RED[0], U1_A[4][1]),
                  VIA_D3_RED, (VIA_D3_RED[0], SH_TOP[5][1]), SH_TOP[5]], z, -1, L_RADIO, 7.6)
    x_nss = SH_BOT[11][0] - 3.2
    trace_3d(sc, [U1_B[6], (x_nss, U1_B[6][1]), (x_nss, SH_BOT[11][1]), SH_BOT[11]], z, -1, L_RADIO, 7.6)
    # Antena U1 b2 -> vía separada -> S1 ANT1
    trace_3d(sc, [U1_B[1], (U1_B[1][0] - 4.4, U1_B[1][1]), (U1_B[1][0] - 4.4, VIA_ANT[1]), VIA_ANT], z, -1, L_ANT, 7.8)
    trace_3d(sc, [VIA_ANT, REDONDA_ANT1], z, -1, L_ANT, 6.8, dashed=True)

    # SPI
    x_sck, x_miso, x_mosi = x_spi0, x_spi0 - 1.5, x_spi0 - 3.0
    trace_3d(sc, [U1_B[3], (x_sck, U1_B[3][1]), (x_sck, SH_BOT[8][1]), SH_BOT[8]], z, -1, L_SPI, 7.2)
    trace_3d(sc, [(x_sck, SH_BOT[8][1]), (x_sck, B_SD[1][1]), B_SD[1]], z, -1, L_SPI, 7.2)
    trace_3d(sc, [U1_B[4], (x_miso, U1_B[4][1]), (x_miso, SH_BOT[9][1]), SH_BOT[9]], z, -1, L_SPI, 7.2)
    trace_3d(sc, [(x_miso, SH_BOT[9][1]), (x_miso, B_SD[3][1]), B_SD[3]], z, -1, L_SPI, 7.2)
    trace_3d(sc, [U1_B[5], (x_mosi, U1_B[5][1]), (x_mosi, SH_BOT[10][1]), SH_BOT[10]], z, -1, L_SPI, 7.2)
    trace_3d(sc, [(x_mosi, SH_BOT[10][1]), (x_mosi, B_SD[2][1]), B_SD[2]], z, -1, L_SPI, 7.2)

    # SD CS
    trace_3d(sc, [SH_TOP[6], (SH_BOT[6][0] + 2.4, SH_TOP[6][1]), (SH_BOT[6][0] + 2.4, y_gap_bot_6_7),
                  (B_SD[0][0] + 3.4, y_gap_bot_6_7), (B_SD[0][0] + 3.4, B_SD[0][1]), B_SD[0]], z, -1, L_SAT, 7.6)

    # Alimentación
    trace_3d(sc, [B_J1_BAT, (B_J1_BAT[0], B_SW_BAT[1]), B_SW_BAT], z, -1, L_ALIM, 7.6)
    trace_3d(sc, [B_SW_VCC, (SH_TOP[0][0] + 2.8, B_SW_VCC[1]), (SH_TOP[0][0] + 2.8, B_F3[1] - 1.6),
                  (B_F3[0], B_F3[1] - 1.6), B_F3], z, -1, L_ALIM, 7.2)
    x_sdv = B_SD[4][0] + 2.0
    trace_3d(sc, [SH_BOT[3], (x_sdv, SH_BOT[3][1]), (x_sdv, B_SD[4][1]), B_SD[4]], z, -1, L_ALIM, 7.2)
    x_u1v = B_MPU[0][0] - 4.0
    y_u1l = U1_A[0][1] - 2.2
    trace_3d(sc, [U1_A[0], (U1_A[0][0] + 2.4, U1_A[0][1]), (U1_A[0][0] + 2.4, y_u1l),
                  (x_u1v, y_u1l), (x_u1v, B_MPU[0][1]), B_MPU[0]], z, -1, L_ALIM, 7.2)

    # I2C
    x_i2c = B_MPU[2][0] - 6.0
    trace_3d(sc, [B_A5, (B_A5[0], y_gap_top_2_3), (x_i2c, y_gap_top_2_3), (x_i2c, B_MPU[2][1]), B_MPU[2]], z, -1, L_I2C, 7.2)
    trace_3d(sc, [B_A4, (B_A4[0], y_gap_top_3_4), (x_i2c - 1.4, y_gap_top_3_4), (x_i2c - 1.4, B_MPU[3][1]), B_MPU[3]], z, -1, L_I2C, 7.2)
    trace_3d(sc, [SH_TOP[4], (x_i2c - 2.8, SH_TOP[4][1]), (x_i2c - 2.8, B_MPU[7][1]), B_MPU[7]], z, -1, L_I2C, 7.2)

    node_3d(sc, (x_sck, SH_BOT[8][1]), z, -1, SPI)
    node_3d(sc, (x_miso, SH_BOT[9][1]), z, -1, SPI)
    node_3d(sc, (x_mosi, SH_BOT[10][1]), z, -1, SPI)
    for i, col in [(0, ALIM), (7, RADIO)]:
        pad_ring_3d(sc, U1_A[i], z, -1, col, square=True)
    for i, col in [(0, MASA), (1, ANT), (2, MASA), (3, SPI), (4, SPI), (5, SPI), (6, RADIO)]:
        pad_ring_3d(sc, U1_B[i], z, -1, col, square=True)
    for i, col in [(0, ALIM), (1, MASA), (2, I2C), (3, I2C), (7, I2C)]:
        pad_ring_3d(sc, B_MPU[i], z, -1, col, square=(i == 0))
    for i, col in [(0, SAT), (1, SPI), (2, SPI), (3, SPI), (4, ALIM), (5, MASA)]:
        pad_ring_3d(sc, B_SD[i], z, -1, col, square=(i == 5))
    for i, col in [(2, AVISO), (4, I2C), (5, RADIO), (6, SAT), (7, AVISO)]:
        pad_ring_3d(sc, SH_TOP[i], z, -1, col)
    for i, col in [(3, ALIM), (8, SPI), (9, SPI), (10, SPI), (11, RADIO)]:
        pad_ring_3d(sc, SH_BOT[i], z, -1, col)
    pad_ring_3d(sc, B_A4, z, -1, I2C); pad_ring_3d(sc, B_A5, z, -1, I2C)
    pad_ring_3d(sc, B_J1_BAT, z, -1, ALIM, square=True); pad_ring_3d(sc, B_J1_GND, z, -1, MASA)
    pad_ring_3d(sc, B_SW_BAT, z, -1, ALIM, r_mm=1.05); pad_ring_3d(sc, B_SW_VCC, z, -1, ALIM, r_mm=1.05)
    pad_ring_3d(sc, B_F3, z, -1, ALIM, r_mm=1.05)
    pad_ring_3d(sc, VIA_D3_RED, z, -1, RADIO, r_mm=1.0)
    pad_ring_3d(sc, VIA_ANT, z, -1, ANT, r_mm=1.1)
    pad_ring_3d(sc, REDONDA_ANT1, z, -1, ANT, r_mm=1.3, square=True)

    im = render_scene_rgba(sc, bg=None)
    ox, oy = (CANVAS_W - im.width) // 2, 130
    out.paste(im, (ox, oy), im)
    P = P_fn(sc, ox, oy, z)

    pill(d, P((ux, uy))[0], P((ux, uy))[1], "S13 · U1 (RFM69HW)", RADIO, tam=T_TAG, anchor="c")
    pill(d, P(VIA_ANT)[0], P(VIA_ANT)[1] + 44, "vía → S1 ANT1", ANT, tam=T_TAG, anchor="c")
    sc.pop_tf()

    yL = 170
    yL = tarjeta_bus(d, 22, yL, 610, "S10 · J1 y S9 · SW1 (cara B)", ALIM, [
        ("+ BAT□", "→ SW1 → centro → F3 VCC"),
        ("− GND ", "→ plano de masa común"),
        ("Límite", "SW1 soporta máx. 100 mA"),
    ])
    yL = tarjeta_bus(d, 22, yL, 610, "Trampas en cobre (cara B)", AVISO, [
        ("D5 ↔  ", "RST unidos (solo INPUT)"),
        ("P1.1□ ", "y F6 a masa (dejar fuera)"),
    ])
    tarjeta_bus(d, 22, yL, 610, "S2 · SD_ADAPTER1 (HW-125)", SAT, [
        ("izq.  ", "CS·D4 → SH1 D4"),
        ("centro", "SCK·D13 MOSI·D11 MISO·D12"),
        ("dcha. ", "VCC 3,3 V · 1:GND□"),
    ])

    xR, yR = CANVAS_W - 632, 170
    yR = tarjeta_bus(d, xR, yR, 610, "S13 · U1 — RFM69HW (cara B)", RADIO, [
        ("a1    ", "3,3V ← SH1 izq. 9 VCC"),
        ("a2–a7 ", "DIO5–0 sin pista (0xFF)"),
        ("a8    ", "RESET ← vía BZ1 ← D3"),
        ("b1,b3 ", "GND · b2 ANT → vía ANT1"),
        ("b4–b7 ", "SCK MISO MOSI NSS(D10)"),
    ])
    tarjeta_bus(d, xR, yR, 610, "S8 · MPU_6050 (arriba B)", I2C, [
        ("1:VCC ", "izq. · 2:GND"),
        ("3:SCL ", "← A5 · 4:SDA ← A4"),
        ("5–7   ", "XCL, XDA, AD0 (libres)"),
        ("8:INT ", "derecha → SH1 D2"),
    ])
    return save_out(out, "mapa_redonda_b.png")


# =============================================================================
# 7. mapa_cuadrada_a.png — Mapa 3D Cara A (2650 × 1620 px, tarjetas >= 7,1 pt)
# =============================================================================
def gen_mapa_cuadrada_a():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA CUADRADA (2250789A_Y6) · CARA SUPERIOR (A) — Mapa 3D",
           "Estación de tierra 3D · Anillo luminoso = pin conectado · Punto blanco = bifurcación")

    sc = Scene3D(azim_deg=-3.0, elev_deg=78.0, width=1340, height=1340, auto_fit=True, margin_frac=0.04)
    draw_placa_cuadrada(sc, t=CUADRADA_T)

    U1_L, U1_R = CUADRADA_U1_L, CUADRADA_U1_R
    SH_I, SH_D, PROG, P1 = CUADRADA_SH1_L, CUADRADA_SH1_R, CUADRADA_SH1_F, CUADRADA_P1
    SD, JBMP, MPU = CUADRADA_SD, CUADRADA_BMP, CUADRADA_MPU
    A4, A5 = CUADRADA_SH1_I2C
    I2C1, I2C2, SER1 = CUADRADA_I2C1, CUADRADA_I2C2, CUADRADA_SERIE1
    A03_S = [CUADRADA_A03[r][2] for r in range(4)]
    J1_B, J1_G = CUADRADA_J1
    SW_B, SW_V = CUADRADA_SW1[1][0], CUADRADA_SW1[1][1]
    z = CUADRADA_T

    y_gap_d3_d2 = (SH_D[6][1] + SH_D[7][1]) / 2.0
    y_gap_d2_g  = (SH_D[7][1] + SH_D[8][1]) / 2.0

    trace_3d(sc, [U1_R[1], (U1_R[1][0] + 3.2, U1_R[1][1]), (U1_R[1][0] + 3.2, 11.2), (SH_I[0][0] - 2.4, 11.2), (SH_I[0][0] - 2.4, SH_I[0][1]), SH_I[0]], z, +1, L_RADIO, 7.6)
    trace_3d(sc, [U1_R[2], (U1_R[2][0] + 4.4, U1_R[2][1]), (U1_R[2][0] + 4.4, 12.2), (SH_I[0][0] - 3.6, 12.2), (SH_I[0][0] - 3.6, SH_I[1][1]), SH_I[1]], z, +1, L_SPI, 7.6)
    trace_3d(sc, [U1_R[3], (U1_R[3][0] + 5.6, U1_R[3][1]), (U1_R[3][0] + 5.6, 13.2), (SH_I[0][0] - 4.8, 13.2), (SH_I[0][0] - 4.8, SH_I[2][1]), SH_I[2]], z, +1, L_SPI, 7.6)
    trace_3d(sc, [U1_R[4], (U1_R[4][0] + 6.8, U1_R[4][1]), (U1_R[4][0] + 6.8, 14.2), (SH_I[0][0] - 6.0, 14.2), (SH_I[0][0] - 6.0, SH_I[3][1]), SH_I[3]], z, +1, L_SPI, 7.6)

    trace_3d(sc, [(SH_I[0][0] - 3.6, SH_I[1][1]), (-12.5, SH_I[1][1]), (-12.5, -23.6), (SD[3][0], -23.6), SD[3]], z, +1, L_SPI, 6.2)
    trace_3d(sc, [(SH_I[0][0] - 4.8, SH_I[2][1]), (-13.7, SH_I[2][1]), (-13.7, -24.5), (SD[2][0], -24.5), SD[2]], z, +1, L_SPI, 6.2)
    trace_3d(sc, [(SH_I[0][0] - 6.0, SH_I[3][1]), (-11.3, SH_I[3][1]), (-11.3, -22.7), (SD[4][0], -22.7), SD[4]], z, +1, L_SPI, 6.2)
    trace_3d(sc, [SH_D[5], (SH_D[5][0] - 2.4, SH_D[5][1]), (SH_D[5][0] - 2.4, -22.0), (SD[5][0], -22.0), SD[5]], z, +1, L_SAT, 7.6)

    trace_3d(sc, [J1_B, SW_B], z, +1, L_ALIM, 7.6)
    trace_3d(sc, [SW_V, (11.6, SW_V[1]), (11.6, -24.0), (PROG[2][0], -24.0), PROG[2]], z, +1, L_ALIM, 7.2)
    trace_3d(sc, [P1[2], PROG[2]], z, +1, L_ALIM, 7.6)
    trace_3d(sc, [PROG[2], (PROG[2][0], SH_I[8][1]), SH_I[8]], z, +1, L_ALIM, 7.2, dashed=True)
    trace_3d(sc, [SH_I[8], (-14.8, SH_I[8][1]), (-14.8, U1_L[7][1]), U1_L[7]], z, +1, L_ALIM, 7.2)
    trace_3d(sc, [(-14.8, SH_I[8][1]), (-19.4, SH_I[8][1]), (-19.4, SD[1][1]), SD[1]], z, +1, L_ALIM, 6.2)

    trace_3d(sc, [A4, (SH_D[0][0] - 3.6, A4[1]), (SH_D[0][0] - 3.6, y_gap_d3_d2), (14.0, y_gap_d3_d2),
                  (14.0, I2C1[0][1]), I2C1[0], I2C2[0], JBMP[2]], z, +1, L_I2C, 7.2)
    trace_3d(sc, [A5, (SH_D[0][0] - 3.6, A5[1]), (SH_D[0][0] - 3.6, y_gap_d2_g), (15.4, y_gap_d2_g),
                  (15.4, I2C1[1][1]), I2C1[1], I2C2[1], JBMP[3]], z, +1, L_I2C, 7.2)
    trace_3d(sc, [(14.0, y_gap_d3_d2), (14.0, MPU[4][1]), MPU[4]], z, +1, L_I2C, 6.2)
    trace_3d(sc, [(15.4, y_gap_d2_g), (15.4, MPU[5][1]), MPU[5]], z, +1, L_I2C, 6.2)
    trace_3d(sc, [SH_D[7], (12.6, SH_D[7][1]), (12.6, MPU[0][1]), MPU[0]], z, +1, L_I2C, 7.2)

    trace_3d(sc, [P1[3], PROG[3]], z, +1, L_UART, 7.2)
    trace_3d(sc, [P1[4], PROG[4]], z, +1, L_UART, 7.2)
    trace_3d(sc, [SH_D[0], (SER1[3][0], SH_D[0][1]), SER1[3]], z, +1, L_EXP, 6.2)
    trace_3d(sc, [SH_D[1], (SER1[2][0], SH_D[1][1]), SER1[2]], z, +1, L_EXP, 6.2)
    for k in range(4):
        trace_3d(sc, [SH_I[4 + k], A03_S[k]], z, +1, L_EXP, 6.2)

    trace_3d(sc, [SH_D[4], (SH_D[4][0] + 1.6, SH_D[4][1]), (SH_D[4][0] + 1.6, SH_D[9][1]), SH_D[9]], z, +1, L_AVISO, 7.8, dashed=True)
    trace_3d(sc, [P1[5], PROG[5]], z, +1, L_AVISO, 7.8)

    for pt, col in [((SH_I[0][0] - 3.6, SH_I[1][1]), SPI), ((SH_I[0][0] - 4.8, SH_I[2][1]), SPI),
                    ((SH_I[0][0] - 6.0, SH_I[3][1]), SPI), ((-14.8, SH_I[8][1]), ALIM),
                    ((PROG[2][0], -24.0), ALIM), ((14.0, y_gap_d3_d2), I2C), ((15.4, y_gap_d2_g), I2C)]:
        node_3d(sc, pt, z, +1, col)

    pad_ring_3d(sc, U1_L[0], z, +1, RADIO, square=True); pad_ring_3d(sc, U1_L[7], z, +1, ALIM, square=True)
    for idx, col in [(1, RADIO), (2, SPI), (3, SPI), (4, SPI), (5, MASA), (6, ANT), (7, MASA)]:
        pad_ring_3d(sc, U1_R[idx], z, +1, col, square=True)
    for i, col in [(0, RADIO), (1, SPI), (2, SPI), (3, SPI), (4, EXP), (5, EXP), (6, EXP), (7, EXP), (8, ALIM), (9, UART), (10, MASA)]:
        pad_ring_3d(sc, SH_I[i], z, +1, col)
    for i, col in [(0, EXP), (1, EXP), (4, AVISO), (5, SAT), (6, RADIO), (7, I2C), (8, MASA), (9, AVISO), (10, UART), (11, UART)]:
        pad_ring_3d(sc, SH_D[i], z, +1, col)
    pad_ring_3d(sc, A4, z, +1, I2C); pad_ring_3d(sc, A5, z, +1, I2C)
    for i, col in [(0, MASA), (1, MASA), (2, ALIM), (3, UART), (4, UART), (5, AVISO)]:
        pad_ring_3d(sc, P1[i], z, +1, col, square=(i == 5))
        pad_ring_3d(sc, PROG[i], z, +1, col, r_mm=1.08)
    for i, col in [(0, MASA), (1, ALIM), (2, SPI), (3, SPI), (4, SPI), (5, SAT)]:
        pad_ring_3d(sc, SD[i], z, +1, col, square=(i == 0))
    for p in [I2C1[0], I2C1[1], I2C2[0], I2C2[1], JBMP[2], JBMP[3], MPU[0], MPU[4], MPU[5]]:
        pad_ring_3d(sc, p, z, +1, I2C, r_mm=1.08)
    for p in [JBMP[5], I2C1[3], I2C2[3], MPU[7], SER1[1]] + [CUADRADA_A03[r][1] for r in range(4)]:
        pad_ring_3d(sc, p, z, +1, ALIM, r_mm=1.05, square=(p in (JBMP[5], I2C1[3], I2C2[3])))
    for p in [JBMP[4], I2C1[2], I2C2[2], MPU[6], SER1[0]] + [CUADRADA_A03[r][0] for r in range(4)]:
        pad_ring_3d(sc, p, z, +1, MASA, r_mm=1.05, square=(p in [CUADRADA_A03[r][0] for r in range(4)]))
    for p in [SER1[2], SER1[3]] + A03_S:
        pad_ring_3d(sc, p, z, +1, EXP, r_mm=1.08)
    pad_ring_3d(sc, J1_B, z, +1, ALIM, square=True); pad_ring_3d(sc, J1_G, z, +1, MASA)
    pad_ring_3d(sc, SW_B, z, +1, ALIM, r_mm=1.05); pad_ring_3d(sc, SW_V, z, +1, ALIM, r_mm=1.05)

    im = render_scene_rgba(sc, bg=None)
    ox, oy = (CANVAS_W - im.width) // 2, 130
    out.paste(im, (ox, oy), im)
    P = P_fn(sc, ox, oy, z)
    pill(d, P(CUADRADA_U1_CTR)[0], P(CUADRADA_U1_CTR)[1], "C1 · U1 (RFM69HW)", RADIO, tam=T_TAG, anchor="c")

    yL = 165
    yL = tarjeta_bus(d, 22, yL, 610, "C1 · U1 (RFM69HW, cara A)", RADIO, [
        ("r2 NSS ", "← D10 · l1 RESET ← D3"),
        ("r3–r5  ", "MOSI D11 MISO D12 SCK D13"),
        ("l8 3,3V", "← izq.9 · r6,r8 GND"),
        ("r7 ANT ", "→ vía → C13 J_ANT1 (B)"),
    ])
    yL = tarjeta_bus(d, 22, yL, 610, "C3 · ADAPTER1 = microSD", SAT, [
        ("¡OJO!  ", "No es UART; es bus SPI"),
        ("1..6   ", "GND□ VCC MISO MOSI SCK CS"),
    ])
    tarjeta_bus(d, 22, yL, 610, "C12 y avisos críticos", AVISO, [
        ("A0–A3 ", "4×3 (GND□, VCC, señal)"),
        ("D5 ↔  ", "RST en cara A (solo INPUT)"),
        ("P1.1□ ", "DTR=GND! (dejar fuera)"),
    ])

    xR, yR = CANVAS_W - 632, 165
    yR = tarjeta_bus(d, xR, yR, 610, "C4 · P1 (FT232RL USB)", UART, [
        ("P1.6/5", "GND / CTS (masa)"),
        ("P1.4  ", "VCC 3,3 V → F3"),
        ("P1.3/2", "TXD → RXI · RXD ← TXO"),
        ("P1.1□ ", "DTR=GND! (dejar fuera)"),
    ])
    yR = tarjeta_bus(d, xR, yR, 610, "Bus I2C (C5, C6, C7)", I2C, [
        ("A4/A5 ", "→ C6 + C5 (BMP) + C7 (MPU)"),
        ("D2 INT", "← C7 · MPU pin 8"),
    ])
    tarjeta_bus(d, xR, yR, 610, "C8, C9, C10 y C11", EXP, [
        ("C9    ", "SERIE1: D9□ D8 VCC GND"),
        ("C8    ", "D7/D6 · VCC · GND□"),
        ("C11/10", "J1 → SW1 → F3 VCC"),
    ])
    return save_out(out, "mapa_cuadrada_a.png")


# =============================================================================
# 8. mapa_cuadrada_b.png — Mapa 3D Cara B (2650 × 1620 px, tarjetas >= 7,1 pt)
# =============================================================================
def gen_mapa_cuadrada_b():
    out = Image.new("RGB", (CANVAS_W, CANVAS_H), BLANCO)
    d = ImageDraw.Draw(out)
    header(d,
           "PLACA CUADRADA (2250789A_Y6) · CARA INFERIOR (B) — Pistas 3D reales",
           "Antena C13 · J_ANT1, pista real U1 RESET → D3 y buses SPI / I2C")

    sc = Scene3D(azim_deg=-3.0, elev_deg=78.0, width=1340, height=1340, auto_fit=True, margin_frac=0.04)
    sc.push_tf(rx=180.0)
    draw_placa_cuadrada(sc, t=CUADRADA_T, b_upright_rx=True)

    CB_SD, CB_P1, CB_JBMP = CUADRADA_SD, CUADRADA_P1, CUADRADA_BMP
    CB_I2C2, CB_I2C1 = CUADRADA_I2C2, CUADRADA_I2C1
    CB_MPU = list(reversed(CUADRADA_MPU))
    SH_I = list(reversed(CUADRADA_SH1_L))
    SH_D = list(reversed(CUADRADA_SH1_R))
    CB_A4, CB_A5 = CUADRADA_SH1_I2C
    J_ANT = CUADRADA_JANT1
    VIA_ANT = (J_ANT[0], 15.0)
    VIA_RST = CUADRADA_U1_L[0]
    z = 0.0

    trace_3d(sc, [SH_D[5], (4.2, SH_D[5][1]), (4.2, -1.5), (-4.0, 7.0), (-4.0, 18.0), (-11.0, VIA_RST[1]), VIA_RST], z, -1, L_RADIO, 8.2)
    trace_3d(sc, [J_ANT, VIA_ANT], z, -1, L_ANT, 8.2)

    y_gap_6_7 = (SH_I[6][1] + SH_I[7][1]) / 2.0
    trace_3d(sc, [CB_SD[5], (-9.4, -7.0), (-7.8, y_gap_6_7), (4.0, y_gap_6_7), SH_D[6]], z, -1, L_SAT, 7.6)
    trace_3d(sc, [CB_SD[4], (-12.0, -5.0), SH_I[8]], z, -1, L_SPI, 7.6)
    trace_3d(sc, [CB_SD[3], (-14.5, -2.0), SH_I[10]], z, -1, L_SPI, 7.6)
    trace_3d(sc, [CB_SD[2], (-16.2, -25.0), (-16.2, SH_I[9][1]), SH_I[9]], z, -1, L_SPI, 6.4, dashed=True)

    trace_3d(sc, [CB_A4, (12.0, CB_A4[1]), (16.4, -12.0), CB_I2C1[0], CB_I2C2[0], CB_JBMP[2]], z, -1, L_I2C, 7.2)
    trace_3d(sc, [CB_A5, (11.0, CB_A5[1]), (18.9, -12.0), CB_I2C1[1], CB_I2C2[1], CB_JBMP[3]], z, -1, L_I2C, 7.2)
    trace_3d(sc, [CB_I2C1[0], (16.4, CB_MPU[3][1]), CB_MPU[3]], z, -1, L_I2C, 6.8)
    trace_3d(sc, [CB_I2C1[1], (18.9, CB_MPU[2][1]), CB_MPU[2]], z, -1, L_I2C, 6.8)
    trace_3d(sc, [SH_D[4], (12.4, SH_D[4][1]), (12.4, CB_MPU[7][1]), CB_MPU[7]], z, -1, L_I2C, 7.2)

    node_3d(sc, CB_I2C1[0], z, -1, I2C); node_3d(sc, CB_I2C1[1], z, -1, I2C)
    pad_ring_3d(sc, J_ANT, z, -1, ANT, r_mm=1.6, square=True); pad_ring_3d(sc, VIA_ANT, z, -1, ANT, r_mm=1.05)
    pad_ring_3d(sc, VIA_RST, z, -1, RADIO, r_mm=1.25, square=True); pad_ring_3d(sc, SH_D[5], z, -1, RADIO)
    pad_ring_3d(sc, SH_D[4], z, -1, I2C); pad_ring_3d(sc, SH_D[6], z, -1, SAT)
    for idx, col in [(8, SPI), (9, SPI), (10, SPI)]:
        pad_ring_3d(sc, SH_I[idx], z, -1, col)
    pad_ring_3d(sc, CB_A4, z, -1, I2C); pad_ring_3d(sc, CB_A5, z, -1, I2C)
    for i, col in [(0, MASA), (1, ALIM), (2, SPI), (3, SPI), (4, SPI), (5, SAT)]:
        pad_ring_3d(sc, CB_SD[i], z, -1, col, square=(i == 0))
    for i, col in [(0, MASA), (1, MASA), (2, ALIM), (3, UART), (4, UART), (5, AVISO)]:
        pad_ring_3d(sc, CB_P1[i], z, -1, col, square=(i == 5))
    for p in [CB_I2C1[0], CB_I2C1[1], CB_I2C2[0], CB_I2C2[1], CB_JBMP[2], CB_JBMP[3]]:
        pad_ring_3d(sc, p, z, -1, I2C, r_mm=1.08)
    for i, col in [(0, ALIM), (1, MASA), (2, I2C), (3, I2C), (7, I2C)]:
        pad_ring_3d(sc, CB_MPU[i], z, -1, col, square=(i == 0))

    im = render_scene_rgba(sc, bg=None)
    ox, oy = (CANVAS_W - im.width) // 2, 130
    out.paste(im, (ox, oy), im)
    P = P_fn(sc, ox, oy, z)
    pill(d, P((-6.5, 22.0))[0], P((-6.5, 22.0))[1], "D3 → U1 l1 RESET", RADIO, tam=T_TAG, anchor="c")
    pill(d, P((J_ANT[0], 20.5))[0], P((J_ANT[0], 20.5))[1] + 58, "C13 J_ANT1 → U1 r7", ANT, tam=T_TAG, anchor="c")
    sc.pop_tf()

    yL = 220
    yL = tarjeta_bus(d, 22, yL, 610, "RESET y Antena (cara B)", RADIO, [
        ("D3    ", "→ pista diagonal → U1 l1"),
        ("J_ANT1", "centro → vía → U1 r7 ANT"),
        ("Later.", "2× GND (admiten SMA)"),
    ])
    tarjeta_bus(d, 22, yL, 610, "C3 · SD y C4 · P1 (arriba)", SAT, [
        ("C3   ", "GND□..CS·D4 (SPI microSD)"),
        ("C4 P1", "GND..TX/RX..DTR=GND!"),
    ])

    xR, yR = CANVAS_W - 632, 220
    tarjeta_bus(d, xR, yR, 610, "Sensores cara B (C5–C7)", I2C, [
        ("C5 BMP", "1:VCC□ a la derecha"),
        ("C6 I2C", "I2C_2 arriba, I2C_1 abajo"),
        ("C7 MPU", "1:VCC arriba, INT abajo"),
    ])
    return save_out(out, "mapa_cuadrada_b.png")


def _run(job):
    return {
        "redonda_a":       gen_redonda_a,
        "redonda_b":       gen_redonda_b,
        "cuadrada_a":      gen_cuadrada_a,
        "cuadrada_b":      gen_cuadrada_b,
        "mapa_redonda_a":  gen_mapa_redonda_a,
        "mapa_redonda_b":  gen_mapa_redonda_b,
        "mapa_cuadrada_a": gen_mapa_cuadrada_a,
        "mapa_cuadrada_b": gen_mapa_cuadrada_b,
    }[job]()


def main():
    jobs = [
        "redonda_a", "redonda_b", "cuadrada_a", "cuadrada_b",
        "mapa_redonda_a", "mapa_redonda_b", "mapa_cuadrada_a", "mapa_cuadrada_b",
    ]
    print(f"=== AUDITORÍA TIPOGRÁFICA + 0 CRUCES (figuras_3d_placas.py, disp_eff={DISP_EFF_W_MM}mm, min={MIN_USED_PX}px={pt_of_px_eff(MIN_USED_PX):.2f}pt) ===")
    with ProcessPoolExecutor() as ex:
        for rel, w, h, _ in ex.map(_run, jobs):
            apt = pt_of_px_eff(MIN_USED_PX)
            status = "OK" if apt >= 7.0 else "FAIL"
            tag = " (0 cruces verificados)" if not rel.startswith("mapa_") else " (mapa 3D)"
            print(f"  [{status}] {rel:26s} {w}x{h}  min={apt:.2f} pt{tag}")
            assert apt >= 7.0, f"Texto demasiado pequeño en {rel}: {apt} pt"


if __name__ == "__main__":
    main()
