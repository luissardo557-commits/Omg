"""
Renderizador de las 12 escenas de "Guardamos tu lugar".
Cada función recibe t_norm (0..1, progreso dentro de la escena) y devuelve
un frame final W x H (PIL Image RGB).

Las partes costosas (fondo + personajes dibujados vectorialmente) se
calculan UNA sola vez por escena y se guardan en caché; cada frame solo
recorta la cámara (Ken Burns) y compone overlays baratos (textos, alphas).
"""
from PIL import Image, ImageDraw
from . import scenes as sc
from . import characters as ch
from . import camera as cam
from . import text_render as tr
from . import draw_utils as du

W, H = 1080, 1920
CW, CH = cam.canvas_size(W, H)

_CACHE = {}


def cached(key, builder):
    if key not in _CACHE:
        _CACHE[key] = builder()
    return _CACHE[key]


def _ease(t):
    return cam.ease_in_out(t)


def _lerp(a, b, t):
    return a + (b - a) * t


def _phone_prop(img, cx, cy, w, h, lit=True):
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                            radius=w * 0.22, fill=(20, 18, 16, 255))
    screen_col = (120, 170, 210, 255) if lit else (40, 40, 42, 255)
    draw.rounded_rectangle([cx - w * 0.38, cy - h * 0.42, cx + w * 0.38, cy + h * 0.42],
                            radius=w * 0.14, fill=screen_col)
    if lit:
        du.radial_glow(img, (cx, cy), w * 1.8, (150, 190, 220), intensity=50)


def _build_mama_bubble(mama_expr):
    bw, bh = int(W * 0.5), int(W * 0.5 * 1.25)
    bubble = Image.new("RGBA", (bw, bh), (0, 0, 0, 255))
    bg_mini = sc.render_honduras_table_background(bw, bh)
    bubble.paste(bg_mini, (0, 0))
    ch.draw_mama(bubble, cx=bw // 2, cy=int(bh * 0.62), scale=int(bh * 0.42),
                 expression=mama_expr, pose="cocina")
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw, bh], radius=int(bw * 0.08), fill=255)
    bubble.putalpha(mask)
    od = ImageDraw.Draw(bubble)
    od.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(bw * 0.08),
                          outline=(235, 235, 230, 255), width=6)
    return bubble


def _video_call_bubble(apartment_img, mama_expr, reveal=1.0):
    if reveal <= 0:
        return
    bubble = cached(("bubble", mama_expr), lambda: _build_mama_bubble(mama_expr))
    bw, bh = bubble.size
    bx, by = int(W * 0.5 - bw / 2), int(H * 0.085)
    if reveal >= 0.999:
        apartment_img.alpha_composite(bubble, (bx, by))
    else:
        tmp = bubble.copy()
        a = tmp.split()[3].point(lambda p: int(p * reveal))
        tmp.putalpha(a)
        apartment_img.alpha_composite(tmp, (bx, by))


# ---------------------------------------------------------------------------
# ESCENA 1 — Contraste inmediato (0:00–0:08)
# ---------------------------------------------------------------------------

def _scene01_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.0, window_glow=0.5)
    ch.draw_marvin(canvas, cx=int(CW * 0.40), cy=int(CH * 0.66), scale=int(CH * 0.17),
                   expression="neutral_nostalgic", pose="mirando_ventana")
    return canvas


def _scene01_inset():
    iw, ih = int(W * 0.42), int(W * 0.42 * 1.3)
    inset = sc.render_honduras_table_background(iw, ih)
    ch.draw_mama(inset, cx=iw // 2, cy=int(ih * 0.6), scale=int(ih * 0.4),
                 expression="happy_bright", pose="cocina")
    return inset


def scene_01(t):
    canvas = cached("s01_canvas", _scene01_canvas)
    zoom = _lerp(1.0, 1.15, _ease(t))
    frame = cam.crop_camera(canvas, W, H, zoom, pan_x=0.46, pan_y=0.55).convert("RGBA")

    inset_alpha = min(1.0, t / 0.3)
    inset = cached("s01_inset", _scene01_inset)
    iw, ih = inset.size
    mask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, iw, ih], radius=int(iw * 0.08), fill=255)
    ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    ov.paste(inset, (int(W * 0.06), int(H * 0.07)), mask)
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([int(W * 0.06), int(H * 0.07), int(W * 0.06) + iw, int(H * 0.07) + ih],
                          radius=int(iw * 0.08), outline=(245, 235, 210, 255), width=5)
    a = ov.split()[3].point(lambda p: int(p * inset_alpha))
    ov.putalpha(a)
    frame.alpha_composite(ov)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 2 — Marvin solo, cena sencilla (0:08–0:18)
# ---------------------------------------------------------------------------

def _scene02_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.0)
    ch.draw_marvin(canvas, cx=int(CW * 0.37), cy=int(CH * 0.63), scale=int(CH * 0.165),
                   expression="neutral_nostalgic", pose="sentado")
    return canvas


def scene_02(t):
    canvas = cached("s02_canvas", _scene02_canvas)
    zoom = _lerp(cam.RENDER_SCALE * 0.95, cam.RENDER_SCALE * 1.08, _ease(t))
    return cam.crop_camera(canvas, W, H, zoom, pan_x=0.42, pan_y=0.5).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 3 — Ventana, calles decoradas, soledad (0:18–0:26)
# ---------------------------------------------------------------------------

def _scene03_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.0, window_glow=0.6)
    ch.draw_marvin(canvas, cx=int(CW * 0.37), cy=int(CH * 0.63), scale=int(CH * 0.165),
                   expression="soft_sad", pose="sentado")
    return canvas


def scene_03(t):
    canvas = cached("s03_canvas", _scene03_canvas)
    zoom = _lerp(cam.RENDER_SCALE * 1.05, cam.RENDER_SCALE * 0.85, _ease(t))
    pan_x = _lerp(0.42, 0.62, _ease(t))
    return cam.crop_camera(canvas, W, H, zoom, pan_x=pan_x, pan_y=0.42).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 4 — Ráfaga de recuerdo (0:26–0:32)
# ---------------------------------------------------------------------------

def _scene04_canvas():
    canvas = sc.render_honduras_table_background(CW, CH)
    ch.draw_mama(canvas, cx=int(CW * 0.5), cy=int(CH * 0.58), scale=int(CH * 0.24),
                 expression="happy_bright", pose="cocina")
    return canvas


def scene_04(t):
    canvas = cached("s04_canvas", _scene04_canvas)
    zoom = _lerp(cam.RENDER_SCALE * 1.1, cam.RENDER_SCALE * 1.25, t)
    frame = cam.crop_camera(canvas, W, H, zoom, pan_x=0.5, pan_y=0.48).convert("RGBA")

    if t < 0.18:
        a = int(255 * (1 - t / 0.18))
        white = Image.new("RGBA", frame.size, (255, 250, 235, a))
        frame.alpha_composite(white)
    elif t > 0.8:
        a = int(255 * ((t - 0.8) / 0.2))
        blue = Image.new("RGBA", frame.size, (20, 28, 40, a))
        frame.alpha_composite(blue)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 5 — Decide llamar (0:32–0:38)
# ---------------------------------------------------------------------------

def _scene05_canvas(lit):
    canvas = sc.render_apartment_background(CW, CH, warmth=0.05)
    ch.draw_marvin(canvas, cx=int(CW * 0.46), cy=int(CH * 0.60), scale=int(CH * 0.165),
                   expression="neutral_nostalgic", pose="sentado", look=(0, 0.3))
    _phone_prop(canvas, cx=int(CW * 0.46 + CH * 0.09), cy=int(CH * 0.72), w=int(CH * 0.045),
                h=int(CH * 0.09), lit=lit)
    return canvas


def scene_05(t):
    lit = t > 0.5
    canvas = cached(f"s05_canvas_{lit}", lambda: _scene05_canvas(lit))
    zoom = _lerp(cam.RENDER_SCALE * 1.1, cam.RENDER_SCALE * 1.3, _ease(t))
    return cam.crop_camera(canvas, W, H, zoom, pan_x=0.52, pan_y=0.58).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 6 — Videollamada, Mamá alegre (0:38–0:50)
# ---------------------------------------------------------------------------

def _scene06_canvas(expr):
    canvas = sc.render_apartment_background(CW, CH, warmth=0.1)
    ch.draw_marvin(canvas, cx=int(CW * 0.46), cy=int(CH * 0.66), scale=int(CH * 0.165),
                   expression=expr, pose="telefono_oreja")
    return canvas


def scene_06(t):
    expr = "surprised_soft" if t < 0.15 else "neutral_nostalgic"
    canvas = cached(f"s06_canvas_{expr}", lambda: _scene06_canvas(expr))
    frame = canvas.convert("RGBA")
    reveal = min(1.0, t / 0.12)
    _video_call_bubble(frame, "happy_bright", reveal=reveal)
    zoom = _lerp(cam.RENDER_SCALE * 1.0, cam.RENDER_SCALE * 1.12, _ease(t))
    return cam.crop_camera(frame, W, H, zoom, pan_x=0.5, pan_y=0.55).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 7 — La mentira: sonrisa fingida (0:50–0:58) — momento central
# ---------------------------------------------------------------------------

def _scene07_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.05, window_glow=0.3)
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.21),
                   expression="forced_smile", pose="telefono_oreja")
    return canvas


def scene_07(t):
    canvas = cached("s07_canvas", _scene07_canvas)
    frame = canvas.convert("RGBA")
    _video_call_bubble(frame, "attentive", reveal=1.0)
    zoom = _lerp(cam.RENDER_SCALE * 1.05, cam.RENDER_SCALE * 1.85, _ease(t))
    pan_y = _lerp(0.52, 0.46, _ease(t))
    return cam.crop_camera(frame, W, H, zoom, pan_x=0.5, pan_y=pan_y).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 8 — Llanto en silencio (0:58–1:04)
# ---------------------------------------------------------------------------

def _scene08_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.0, window_glow=0.25)
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.20),
                   expression="crying_silent", pose="sentado", head_tilt=0.35)
    return canvas


def scene_08(t):
    canvas = cached("s08_canvas", _scene08_canvas)
    zoom = _lerp(cam.RENDER_SCALE * 1.7, cam.RENDER_SCALE * 1.9, _ease(t))
    return cam.crop_camera(canvas, W, H, zoom, pan_x=0.5, pan_y=0.46).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 9 — Mensaje de la hermana (1:04–1:12)
# ---------------------------------------------------------------------------

def _scene09_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.0, window_glow=0.3)
    ch.draw_marvin(canvas, cx=int(CW * 0.46), cy=int(CH * 0.66), scale=int(CH * 0.165),
                   expression="surprised_soft", pose="sentado")
    _phone_prop(canvas, cx=int(CW * 0.46 + CH * 0.09), cy=int(CH * 0.72), w=int(CH * 0.05),
                h=int(CH * 0.1), lit=True)
    return canvas


def scene_09(t):
    canvas = cached("s09_canvas", _scene09_canvas)
    zoom = _lerp(cam.RENDER_SCALE * 1.1, cam.RENDER_SCALE * 1.15, t)
    frame = cam.crop_camera(canvas, W, H, zoom, pan_x=0.5, pan_y=0.55).convert("RGBA")

    reveal = min(1.0, max(0.0, (t - 0.15) / 0.5))
    if reveal > 0:
        full_msg = ("Hermano, te extrañamos mucho. Mamá dice que hoy falta alguien "
                    "en la mesa. Guardamos tu lugar. Te queremos.")
        n_chars = int(len(full_msg) * reveal)
        tr.draw_phone_message(frame, [full_msg[:n_chars]])
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 10 — Confesión (1:12–1:24) — clímax
# ---------------------------------------------------------------------------

def _scene10_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.08, window_glow=0.4)
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.20),
                   expression="vulnerable_confessing", pose="telefono_oreja")
    return canvas


def scene_10(t):
    canvas = cached("s10_canvas", _scene10_canvas)
    frame = canvas.convert("RGBA")
    mama_expr = "attentive" if t < 0.5 else "warm_tender"
    _video_call_bubble(frame, mama_expr, reveal=1.0)
    zoom = _lerp(cam.RENDER_SCALE * 1.35, cam.RENDER_SCALE * 1.5, _ease(t))
    return cam.crop_camera(frame, W, H, zoom, pan_x=0.5, pan_y=0.48).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 11 — Resolución, consuelo de Mamá (1:24–1:34)
# ---------------------------------------------------------------------------

def _scene11_canvas_mama():
    canvas = sc.render_honduras_table_background(CW, CH)
    ch.draw_mama(canvas, cx=int(CW * 0.5), cy=int(CH * 0.58), scale=int(CH * 0.23),
                 expression="firm_loving", pose="de_pie")
    return canvas


def _scene11_canvas_marvin():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.3, window_glow=0.6)
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.20),
                   expression="relieved_hope", pose="sentado")
    return canvas


def scene_11(t):
    if t < 0.5:
        tt = t / 0.5
        canvas = cached("s11_canvas_mama", _scene11_canvas_mama)
        zoom = _lerp(cam.RENDER_SCALE * 1.15, cam.RENDER_SCALE * 1.3, _ease(tt))
        return cam.crop_camera(canvas, W, H, zoom, pan_x=0.5, pan_y=0.5).convert("RGB")
    else:
        tt = (t - 0.5) / 0.5
        canvas = cached("s11_canvas_marvin", _scene11_canvas_marvin)
        zoom = _lerp(cam.RENDER_SCALE * 1.3, cam.RENDER_SCALE * 1.15, _ease(tt))
        return cam.crop_camera(canvas, W, H, zoom, pan_x=0.5, pan_y=0.48).convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 12 — Cierre y mensaje final (1:34–2:00)
# ---------------------------------------------------------------------------

def _scene12_canvas():
    canvas = sc.render_apartment_background(CW, CH, warmth=0.65, window_glow=0.85)
    ch.draw_marvin(canvas, cx=int(CW * 0.58), cy=int(CH * 0.60), scale=int(CH * 0.165),
                   expression="relieved_hope", pose="de_pie")
    return canvas


def scene_12(t):
    if t < 0.75:
        tt = t / 0.75
        canvas = cached("s12_canvas", _scene12_canvas)
        zoom = _lerp(cam.RENDER_SCALE * 1.0, cam.RENDER_SCALE * 0.82, _ease(tt))
        frame = cam.crop_camera(canvas, W, H, zoom, pan_x=0.55, pan_y=0.5).convert("RGBA")
        if t > 0.62:
            fade = (t - 0.62) / 0.13
            black = Image.new("RGBA", frame.size, (8, 8, 10, int(255 * min(1.0, fade))))
            frame.alpha_composite(black)
        return frame.convert("RGB")
    else:
        tt = (t - 0.75) / 0.25
        frame = Image.new("RGBA", (W, H), (8, 8, 10, 255))
        od = ImageDraw.Draw(frame)
        a = int(255 * min(1.0, tt / 0.3))
        heart_fnt = tr.font(int(H * 0.048))
        tag1 = "❤️ FELIZ NAVIDAD, MIGRANTE."
        tag2 = "\u201cLa distancia separa los cuerpos,"
        tag3 = "pero nunca el amor de una familia.\u201d"
        for txt, fnt, col, yfrac in [
            (tag1, heart_fnt, (245, 220, 180, a), 0.42),
            (tag2, tr.font(int(H * 0.03), bold=False), (235, 235, 230, a), 0.52),
            (tag3, tr.font(int(H * 0.03), bold=False), (235, 235, 230, a), 0.565),
        ]:
            w = od.textlength(txt, font=fnt)
            od.text((W / 2 - w / 2, H * yfrac), txt, font=fnt, fill=col)
        return frame.convert("RGB")
