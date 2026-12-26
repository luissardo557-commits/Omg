"""
Escenarios vectoriales: ESC-01 (apartamento, EE.UU.) y ESC-03 (casa en Honduras).
Dibujo 100% procedural con PIL, siguiendo la dirección artística aprobada.
"""

import math
import random
from PIL import ImageDraw, ImageFilter, Image
from . import draw_utils as du

# Paletas (de la dirección artística)
US_AZUL_NOCHE = (27, 42, 60, 255)
US_AZUL_GRIS = (74, 92, 112, 255)
US_GRIS_FRIO = (138, 145, 153, 255)
US_LUZ_CALIDA = (232, 184, 115, 255)

HN_DORADO = (232, 163, 61, 255)
HN_ROJO = (178, 58, 46, 255)
HN_VERDE = (62, 92, 62, 255)
HN_CREMA = (246, 227, 192, 255)

random.seed(7)


def _city_skyline(img, W, H, horizon_y, palette_building, n=9, seed=1):
    rnd = random.Random(seed)
    draw = ImageDraw.Draw(img, "RGBA")
    x = -W * 0.05
    while x < W * 1.05:
        bw = rnd.uniform(W * 0.07, W * 0.15)
        bh = rnd.uniform(H * 0.12, H * 0.32)
        shade = rnd.uniform(0.85, 1.15)
        col = tuple(min(255, int(c * shade)) for c in palette_building[:3]) + (255,)
        draw.rectangle([x, horizon_y - bh, x + bw, horizon_y + 4], fill=col)
        # ventanitas
        wy = horizon_y - bh + bh * 0.12
        while wy < horizon_y - bh * 0.1:
            wx = x + bw * 0.15
            while wx < x + bw * 0.85:
                if rnd.random() < 0.55:
                    lit = rnd.random() < 0.5
                    wcol = (HN_DORADO if lit else US_GRIS_FRIO)
                    a = 230 if lit else 120
                    draw.rectangle([wx, wy, wx + bw * 0.08, wy + bh * 0.05],
                                   fill=wcol[:3] + (a,))
                wx += bw * 0.18
            wy += bh * 0.14
        x += bw * 0.8


def _christmas_lights(img, x0, x1, y_base, sag, n=14, seed=2):
    rnd = random.Random(seed)
    draw = ImageDraw.Draw(img, "RGBA")
    colors = [(200, 60, 50, 255), (60, 150, 90, 255), (232, 184, 70, 255), (90, 140, 200, 255)]
    pts = []
    for i in range(n + 1):
        t = i / n
        x = du.lerp(x0, x1, t)
        y = y_base + sag * math.sin(math.pi * t)
        pts.append((x, y))
    draw.line(pts, fill=(40, 40, 40, 200), width=3)
    for i, (x, y) in enumerate(pts):
        col = colors[i % len(colors)]
        du.radial_glow(img, (x, y + 6), 22, col[:3], intensity=90)
        draw.ellipse([x - 5, y, x + 5, y + 12], fill=col)


def render_apartment_background(W, H, warmth=0.0, window_glow=0.55):
    """
    ESC-01: apartamento humilde de Marvin, EE.UU.
    warmth: 0..1 — cuánta luz cálida entra (sube levemente al final de la historia).
    """
    img = du.new_canvas(W, H)
    w, h = img.size
    draw = ImageDraw.Draw(img, "RGBA")

    wall_top = du.lerp_color(US_AZUL_NOCHE, (40, 52, 66), warmth * 0.4)
    wall_bot = du.lerp_color((18, 26, 36), (46, 48, 50), warmth * 0.3)
    du.vertical_gradient(img, (0, 0, w, h), wall_top, wall_bot)

    # --- ventana grande a la derecha ---
    win_x0, win_y0, win_x1, win_y1 = int(w * 0.46), int(h * 0.10), int(w * 0.92), int(h * 0.46)
    draw.rounded_rectangle([win_x0 - 10, win_y0 - 10, win_x1 + 10, win_y1 + 10], radius=14,
                            fill=(20, 18, 16, 255))
    sky_top = du.lerp_color((10, 14, 24), (18, 24, 38), 0)
    sky_bot = du.lerp_color((30, 36, 50), (30, 36, 50), 0)
    du.vertical_gradient(img, (win_x0, win_y0, win_x1, win_y1), sky_top, sky_bot)
    horizon = win_y0 + (win_y1 - win_y0) * 0.72
    _city_skyline(img, win_x1 - win_x0, win_y1 - win_y0, int(horizon - win_y0), US_AZUL_GRIS, seed=5)
    # recortamos el skyline dentro del marco de ventana pegando una máscara simple:
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([win_x0, win_y0, win_x1, win_y1], radius=6, fill=255)
    base = du.new_canvas(0, 0)  # noop placeholder to keep structure simple
    # luces navideñas de la calle, vistas a través de la ventana
    _christmas_lights(img, win_x0 + 10, win_x1 - 10, win_y0 + (win_y1 - win_y0) * 0.78, 14, n=10, seed=9)
    # cruz de la ventana
    draw.line([(win_x0, (win_y0 + win_y1) / 2), (win_x1, (win_y0 + win_y1) / 2)],
              fill=(14, 12, 10, 255), width=6)
    draw.line([((win_x0 + win_x1) / 2, win_y0), ((win_x0 + win_x1) / 2, win_y1)],
              fill=(14, 12, 10, 255), width=6)
    draw.rounded_rectangle([win_x0 - 10, win_y0 - 10, win_x1 + 10, win_y1 + 10], radius=14,
                            outline=(10, 9, 8, 255), width=10)

    glow_col = du.lerp_color(US_LUZ_CALIDA[:3], (255, 230, 190), 0.2)
    du.radial_glow(img, (win_x0, (win_y0 + win_y1) // 2), int(w * 0.28 * window_glow + w * 0.05),
                    glow_col, intensity=int(70 * window_glow + 20))

    # --- mesa pequeña en primer plano ---
    table_y = int(h * 0.80)
    draw.rounded_rectangle([int(w * 0.08), table_y, int(w * 0.62), table_y + int(h * 0.05)],
                            radius=10, fill=(90, 66, 48, 255))
    draw.rectangle([int(w * 0.12), table_y + int(h * 0.05), int(w * 0.16), int(h * 0.98)],
                   fill=(70, 50, 36, 255))
    draw.rectangle([int(w * 0.54), table_y + int(h * 0.05), int(w * 0.58), int(h * 0.98)],
                   fill=(70, 50, 36, 255))
    # plato + vaso (cena sencilla)
    draw.ellipse([int(w * 0.20), table_y - 10, int(w * 0.34), table_y + 10], fill=(235, 232, 225, 255))
    draw.ellipse([int(w * 0.22), table_y - 6, int(w * 0.32), table_y + 4], fill=(170, 120, 80, 255))
    draw.rounded_rectangle([int(w * 0.40), table_y - 34, int(w * 0.44), table_y + 4], radius=5,
                            fill=(200, 220, 230, 180))
    # foto familiar apoyada
    draw.rectangle([int(w * 0.47), table_y - 46, int(w * 0.55), table_y + 2], fill=(250, 248, 240, 255))
    draw.rectangle([int(w * 0.475), table_y - 41, int(w * 0.545), table_y - 4], fill=HN_DORADO[:3] + (255,))
    # una pequeña luz/adorno navideño solitario sobre la mesa
    du.radial_glow(img, (int(w * 0.30), table_y - 30), 40, (255, 210, 140), intensity=70)
    draw.ellipse([int(w * 0.285), table_y - 44, int(w * 0.315), table_y - 16], fill=(210, 60, 50, 255))

    return du.finish(img, W, H)


def render_honduras_table_background(W, H):
    """ESC-03: cocina / mesa familiar navideña en Honduras — cálida y luminosa."""
    img = du.new_canvas(W, H)
    w, h = img.size
    draw = ImageDraw.Draw(img, "RGBA")

    du.vertical_gradient(img, (0, 0, w, h), (90, 58, 40, 255), (150, 98, 58, 255))

    # pared con textura simple de ladrillo/adobe cálido
    for i in range(0, h, int(h * 0.09)):
        draw.line([(0, i), (w, i)], fill=(0, 0, 0, 25), width=4)

    # guirnalda de luces navideñas colgando arriba
    _christmas_lights(img, int(w * 0.02), int(w * 0.98), int(h * 0.08), 40, n=16, seed=3)

    # adorno de pared (corona navideña simplificada)
    wreath_c = (int(w * 0.80), int(h * 0.22))
    draw.ellipse([wreath_c[0] - 55, wreath_c[1] - 55, wreath_c[0] + 55, wreath_c[1] + 55],
                 outline=HN_VERDE, width=20)
    draw.ellipse([wreath_c[0] - 14, wreath_c[1] - 70, wreath_c[0] + 14, wreath_c[1] - 42],
                 fill=HN_ROJO)

    # mesa larga navideña
    table_y = int(h * 0.74)
    draw.rounded_rectangle([int(w * 0.03), table_y, int(w * 0.97), table_y + int(h * 0.05)],
                            radius=10, fill=(196, 154, 90, 255))
    draw.rounded_rectangle([int(w * 0.03), table_y, int(w * 0.97), table_y + int(h * 0.018)],
                            radius=6, fill=HN_CREMA)
    for lx in (0.08, 0.90):
        draw.rectangle([int(w * lx), table_y + int(h * 0.05), int(w * lx) + 10, int(h * 0.98)],
                       fill=(120, 86, 52, 255))

    # nacatamales (bultos envueltos en hoja) y pan navideño sobre la mesa
    rnd = random.Random(11)
    for i in range(5):
        bx = int(w * (0.14 + i * 0.16))
        by = table_y - rnd.randint(14, 22)
        draw.rounded_rectangle([bx, by, bx + 54, by + 26], radius=8, fill=(90, 120, 60, 255))
        draw.line([(bx + 2, by + 13), (bx + 52, by + 13)], fill=(60, 86, 40, 255), width=3)
    draw.ellipse([int(w * 0.70), table_y - 34, int(w * 0.84), table_y - 2], fill=(214, 168, 96, 255))

    # vapor sutil sobre la comida (se puede animar variando esto por frame)
    du.radial_glow(img, (int(w * 0.5), table_y - 30), int(w * 0.5), HN_DORADO[:3], intensity=36)

    return du.finish(img, W, H)


# ---------------------------------------------------------------------------
# Overlays baratos por frame (sin supersampling, para no afectar rendimiento)
# ---------------------------------------------------------------------------

_SNOW_CACHE = {}
_MOTE_CACHE = {}


def _snow_particles(W, H, seed, n):
    key = (seed, n)
    if key not in _SNOW_CACHE:
        rnd = random.Random(seed)
        parts = []
        for _ in range(n):
            parts.append(dict(
                x0=rnd.uniform(0, W), y0=rnd.uniform(-H, H),
                speed=rnd.uniform(0.025, 0.07) * H,
                sway=rnd.uniform(6, 22), freq=rnd.uniform(0.15, 0.4),
                phase=rnd.uniform(0, 6.28), r=rnd.uniform(1.6, 4.2),
                a=rnd.randint(110, 210),
            ))
        _SNOW_CACHE[key] = parts
    return _SNOW_CACHE[key]


def add_snow(frame, W, H, t_abs, seed=1, n=34):
    """Nieve cayendo suavemente, dibujada directamente a resolución final
    (barato: sin supersampling ni blur) para usar en cada frame."""
    draw = ImageDraw.Draw(frame, "RGBA")
    for p in _snow_particles(W, H, seed, n):
        y = (p["y0"] + t_abs * p["speed"]) % (H + 40) - 20
        x = p["x0"] + p["sway"] * math.sin(t_abs * p["freq"] * 2 * math.pi + p["phase"])
        r = p["r"]
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, p["a"]))
    return frame


def _mote_particles(W, H, seed, n):
    key = (seed, n)
    if key not in _MOTE_CACHE:
        rnd = random.Random(seed)
        parts = []
        for _ in range(n):
            parts.append(dict(
                x=rnd.uniform(W * 0.1, W * 0.9), y=rnd.uniform(H * 0.3, H * 0.9),
                speed=rnd.uniform(0.008, 0.02) * H, freq=rnd.uniform(0.1, 0.25),
                phase=rnd.uniform(0, 6.28), r=rnd.uniform(2.0, 5.0),
                a=rnd.randint(50, 120),
            ))
        _MOTE_CACHE[key] = parts
    return _MOTE_CACHE[key]


def add_warm_motes(frame, W, H, t_abs, seed=2, n=14):
    """Partículas cálidas (polvo/luz) flotando despacio, para dar vida al
    ambiente de la cocina en Honduras sin costo de blur por frame."""
    draw = ImageDraw.Draw(frame, "RGBA")
    for p in _mote_particles(W, H, seed, n):
        y = (p["y"] - t_abs * p["speed"]) % H
        x = p["x"] + 10 * math.sin(t_abs * p["freq"] * 2 * math.pi + p["phase"])
        r = p["r"]
        draw.ellipse([x - r, y - r, x + r, y + r], fill=HN_DORADO[:3] + (p["a"],))
    return frame
