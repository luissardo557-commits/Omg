"""
Renderizador de las 12 escenas de "Guardamos tu lugar" — v2.
Cada función recibe (t_norm, t_abs) y devuelve un frame final W x H
(PIL Image RGB). t_norm: progreso 0..1 dentro de la escena. t_abs:
segundo absoluto en el video completo (para que overlays como la nieve
fluyan de forma continua entre escenas).

Las partes costosas (fondo con degradados/resplandores) se cachean por
separado de los personajes, así variantes como el parpadeo no obligan a
recalcular el fondo entero cada vez.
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


def _is_blinking(t_abs, period=3.6, dur=0.12, phase=0.0):
    return ((t_abs + phase) % period) < dur


def _bg_apartment(warmth=0.0, window_glow=0.55):
    key = ("bg_apt", round(warmth, 3), round(window_glow, 3))
    return cached(key, lambda: sc.render_apartment_background(CW, CH, warmth, window_glow))


def _bg_honduras():
    return cached(("bg_hnd",), lambda: sc.render_honduras_table_background(CW, CH))


def _phone_prop(img, cx, cy, w, h, lit=True):
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                            radius=w * 0.22, fill=(20, 18, 16, 255))
    screen_col = (120, 170, 210, 255) if lit else (40, 40, 42, 255)
    draw.rounded_rectangle([cx - w * 0.38, cy - h * 0.42, cx + w * 0.38, cy + h * 0.42],
                            radius=w * 0.14, fill=screen_col)
    if lit:
        du.radial_glow(img, (cx, cy), w * 1.8, (150, 190, 220), intensity=50)


def _build_mama_bubble(mama_expr, blink=False):
    bw, bh = int(W * 0.5), int(W * 0.5 * 1.25)
    bubble = Image.new("RGBA", (bw, bh), (0, 0, 0, 255))
    bg_mini = sc.render_honduras_table_background(bw, bh)
    bubble.paste(bg_mini, (0, 0))
    ch.draw_mama(bubble, cx=bw // 2, cy=int(bh * 0.62), scale=int(bh * 0.42),
                 expression=mama_expr, pose="cocina", blink=blink)
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw, bh], radius=int(bw * 0.08), fill=255)
    bubble.putalpha(mask)
    od = ImageDraw.Draw(bubble)
    od.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(bw * 0.08),
                          outline=(235, 235, 230, 255), width=6)
    return bubble


def _video_call_bubble(apartment_img, mama_expr, reveal=1.0, blink=False):
    if reveal <= 0:
        return
    bubble = cached(("bubble", mama_expr, blink), lambda: _build_mama_bubble(mama_expr, blink))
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
# ESCENA 1 — Contraste inmediato (0:00–0:15)
# ---------------------------------------------------------------------------

def _scene01_canvas(blink):
    canvas = _bg_apartment(warmth=0.0, window_glow=0.5).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.40), cy=int(CH * 0.66), scale=int(CH * 0.17),
                   expression="neutral_nostalgic", pose="mirando_ventana", blink=blink)
    return canvas


def _scene01_inset():
    iw, ih = int(W * 0.42), int(W * 0.42 * 1.3)
    inset = sc.render_honduras_table_background(iw, ih)
    ch.draw_mama(inset, cx=iw // 2, cy=int(ih * 0.6), scale=int(ih * 0.4),
                 expression="happy_bright", pose="cocina")
    return inset


def scene_01(t, t_abs=0.0):
    blink = _is_blinking(t_abs, phase=0.4)
    canvas = cached(("s01", blink), lambda: _scene01_canvas(blink))
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, 1.0, 0.50, 0.56),
        (0.55, 1.08, 0.45, 0.54),
        (1.0, 1.18, 0.43, 0.52),
    ], drift_seed=1).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1)

    inset_alpha = min(1.0, t / 0.2)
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
# ESCENA 2 — Marvin solo, cena sencilla (0:15–0:25.5)
# ---------------------------------------------------------------------------

def _scene02_canvas(blink):
    canvas = _bg_apartment(warmth=0.0).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.37), cy=int(CH * 0.63), scale=int(CH * 0.165),
                   expression="neutral_nostalgic", pose="sentado", blink=blink)
    return canvas


def scene_02(t, t_abs=0.0):
    blink = _is_blinking(t_abs, phase=1.1)
    canvas = cached(("s02", blink), lambda: _scene02_canvas(blink))
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, cam.RENDER_SCALE * 0.95, 0.40, 0.52),
        (0.5, cam.RENDER_SCALE * 1.0, 0.44, 0.49),
        (1.0, cam.RENDER_SCALE * 1.08, 0.42, 0.5),
    ], drift_seed=2).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 3 — Ventana, calles decoradas, soledad (0:25.5–0:35.5)
# ---------------------------------------------------------------------------

def _scene03_canvas(blink):
    canvas = _bg_apartment(warmth=0.0, window_glow=0.6).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.37), cy=int(CH * 0.63), scale=int(CH * 0.165),
                   expression="soft_sad", pose="sentado", blink=blink)
    return canvas


def scene_03(t, t_abs=0.0):
    blink = _is_blinking(t_abs, phase=2.0)
    canvas = cached(("s03", blink), lambda: _scene03_canvas(blink))
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.05, 0.40, 0.44),
        (0.6, cam.RENDER_SCALE * 0.92, 0.55, 0.42),
        (1.0, cam.RENDER_SCALE * 0.85, 0.63, 0.40),
    ], drift_seed=3).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1, n=42)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 4 — Ráfaga de recuerdo (0:35.5–0:41)
# ---------------------------------------------------------------------------

def _scene04_canvas():
    canvas = _bg_honduras().copy()
    ch.draw_mama(canvas, cx=int(CW * 0.5), cy=int(CH * 0.58), scale=int(CH * 0.24),
                 expression="happy_bright", pose="cocina")
    return canvas


def scene_04(t, t_abs=0.0):
    canvas = cached("s04_canvas", _scene04_canvas)
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.1, 0.5, 0.5),
        (1.0, cam.RENDER_SCALE * 1.28, 0.52, 0.46),
    ], drift_seed=4, drift_amp=0.01).convert("RGBA")
    sc.add_warm_motes(frame, W, H, t_abs, seed=2)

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
# ESCENA 5 — Decide llamar (0:41–0:47.5)
# ---------------------------------------------------------------------------

def _scene05_canvas(lit, blink):
    canvas = _bg_apartment(warmth=0.05).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.46), cy=int(CH * 0.60), scale=int(CH * 0.165),
                   expression="neutral_nostalgic", pose="sentado", look=(0, 0.3), blink=blink)
    _phone_prop(canvas, cx=int(CW * 0.46 + CH * 0.09), cy=int(CH * 0.72), w=int(CH * 0.045),
                h=int(CH * 0.09), lit=lit)
    return canvas


def scene_05(t, t_abs=0.0):
    lit = t > 0.5
    blink = _is_blinking(t_abs, phase=0.7)
    canvas = cached(("s05", lit, blink), lambda: _scene05_canvas(lit, blink))
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.1, 0.50, 0.55),
        (0.5, cam.RENDER_SCALE * 1.18, 0.53, 0.58),
        (1.0, cam.RENDER_SCALE * 1.3, 0.52, 0.58),
    ], drift_seed=5).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 6 — Videollamada, Mamá alegre (0:47.5–1:03)
# ---------------------------------------------------------------------------

def _scene06_canvas(expr, blink):
    canvas = _bg_apartment(warmth=0.1).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.46), cy=int(CH * 0.66), scale=int(CH * 0.165),
                   expression=expr, pose="telefono_oreja", blink=blink)
    return canvas


def scene_06(t, t_abs=0.0):
    expr = "surprised_soft" if t < 0.15 else "neutral_nostalgic"
    blink = _is_blinking(t_abs, phase=1.4)
    canvas = cached(("s06", expr, blink), lambda: _scene06_canvas(expr, blink))
    frame = canvas.convert("RGBA")
    reveal = min(1.0, t / 0.12)
    mama_blink = _is_blinking(t_abs, phase=2.6)
    _video_call_bubble(frame, "happy_bright", reveal=reveal, blink=mama_blink)
    frame = cam.path_camera(frame, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.0, 0.5, 0.57),
        (0.5, cam.RENDER_SCALE * 1.06, 0.48, 0.55),
        (1.0, cam.RENDER_SCALE * 1.12, 0.5, 0.55),
    ], drift_seed=6).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 7 — La mentira: sonrisa fingida (1:03–1:11) — momento central
# ---------------------------------------------------------------------------

def _scene07_canvas(blink):
    canvas = _bg_apartment(warmth=0.05, window_glow=0.3).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.21),
                   expression="forced_smile", pose="telefono_oreja", blink=blink)
    return canvas


def scene_07(t, t_abs=0.0):
    blink = _is_blinking(t_abs, phase=0.2, period=2.6)
    canvas = cached(("s07", blink), lambda: _scene07_canvas(blink))
    frame = canvas.convert("RGBA")
    _video_call_bubble(frame, "attentive", reveal=1.0)
    frame = cam.path_camera(frame, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.05, 0.5, 0.52),
        (0.45, cam.RENDER_SCALE * 1.4, 0.5, 0.49),
        (1.0, cam.RENDER_SCALE * 1.85, 0.5, 0.46),
    ], drift_seed=7, drift_amp=0.004).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 8 — Llanto en silencio (1:11–1:15.5)
# ---------------------------------------------------------------------------

def _scene08_canvas():
    canvas = _bg_apartment(warmth=0.0, window_glow=0.25).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.20),
                   expression="crying_silent", pose="sentado", head_tilt=0.35)
    return canvas


def scene_08(t, t_abs=0.0):
    canvas = cached("s08_canvas", _scene08_canvas)
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.7, 0.5, 0.47),
        (1.0, cam.RENDER_SCALE * 1.9, 0.5, 0.45),
    ], drift_seed=8, drift_amp=0.003).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1, n=20)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 9 — Mensaje de la hermana (1:15.5–1:22.5)
# ---------------------------------------------------------------------------

def _scene09_canvas(blink):
    canvas = _bg_apartment(warmth=0.0, window_glow=0.3).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.46), cy=int(CH * 0.66), scale=int(CH * 0.165),
                   expression="surprised_soft", pose="sentado", blink=blink)
    _phone_prop(canvas, cx=int(CW * 0.46 + CH * 0.09), cy=int(CH * 0.72), w=int(CH * 0.05),
                h=int(CH * 0.1), lit=True)
    return canvas


def scene_09(t, t_abs=0.0):
    blink = _is_blinking(t_abs, phase=0.9)
    canvas = cached(("s09", blink), lambda: _scene09_canvas(blink))
    frame = cam.path_camera(canvas, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.1, 0.5, 0.55),
        (1.0, cam.RENDER_SCALE * 1.16, 0.5, 0.56),
    ], drift_seed=9).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1)

    reveal = min(1.0, max(0.0, (t - 0.15) / 0.5))
    if reveal > 0:
        full_msg = ("Hermano, te extrañamos mucho. Mamá dice que hoy falta alguien "
                    "en la mesa. Guardamos tu lugar. Te queremos.")
        n_chars = int(len(full_msg) * reveal)
        tr.draw_phone_message(frame, [full_msg[:n_chars]])
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 10 — Confesión (1:22.5–1:30) — clímax
# ---------------------------------------------------------------------------

def _scene10_canvas(blink):
    canvas = _bg_apartment(warmth=0.08, window_glow=0.4).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.20),
                   expression="vulnerable_confessing", pose="telefono_oreja", blink=blink)
    return canvas


def scene_10(t, t_abs=0.0):
    blink = _is_blinking(t_abs, phase=1.9, period=3.0)
    canvas = cached(("s10", blink), lambda: _scene10_canvas(blink))
    frame = canvas.convert("RGBA")
    mama_expr = "attentive" if t < 0.5 else "warm_tender"
    mama_blink = _is_blinking(t_abs, phase=0.5)
    _video_call_bubble(frame, mama_expr, reveal=1.0, blink=mama_blink)
    frame = cam.path_camera(frame, W, H, t, [
        (0.0, cam.RENDER_SCALE * 1.35, 0.5, 0.49),
        (1.0, cam.RENDER_SCALE * 1.5, 0.5, 0.47),
    ], drift_seed=10, drift_amp=0.004).convert("RGBA")
    sc.add_snow(frame, W, H, t_abs, seed=1, n=20)
    return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 11 — Resolución, consuelo de Mamá (1:30–1:39)
# ---------------------------------------------------------------------------

def _scene11_canvas_mama(blink):
    canvas = _bg_honduras().copy()
    ch.draw_mama(canvas, cx=int(CW * 0.5), cy=int(CH * 0.58), scale=int(CH * 0.23),
                 expression="firm_loving", pose="de_pie", blink=blink)
    return canvas


def _scene11_canvas_marvin(blink):
    canvas = _bg_apartment(warmth=0.3, window_glow=0.6).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.5), cy=int(CH * 0.60), scale=int(CH * 0.20),
                   expression="relieved_hope", pose="sentado", blink=blink)
    return canvas


def scene_11(t, t_abs=0.0):
    if t < 0.5:
        tt = t / 0.5
        blink = _is_blinking(t_abs, phase=0.3)
        canvas = cached(("s11m", blink), lambda: _scene11_canvas_mama(blink))
        frame = cam.path_camera(canvas, W, H, tt, [
            (0.0, cam.RENDER_SCALE * 1.15, 0.5, 0.52),
            (1.0, cam.RENDER_SCALE * 1.3, 0.48, 0.5),
        ], drift_seed=11).convert("RGBA")
        sc.add_warm_motes(frame, W, H, t_abs, seed=2)
        return frame.convert("RGB")
    else:
        tt = (t - 0.5) / 0.5
        blink = _is_blinking(t_abs, phase=1.6)
        canvas = cached(("s11v", blink), lambda: _scene11_canvas_marvin(blink))
        frame = cam.path_camera(canvas, W, H, tt, [
            (0.0, cam.RENDER_SCALE * 1.3, 0.5, 0.5),
            (1.0, cam.RENDER_SCALE * 1.15, 0.52, 0.48),
        ], drift_seed=12).convert("RGBA")
        sc.add_snow(frame, W, H, t_abs, seed=1, n=18)
        return frame.convert("RGB")


# ---------------------------------------------------------------------------
# ESCENA 12 — Cierre y mensaje final (1:39–2:00)
# ---------------------------------------------------------------------------

def _scene12_canvas(blink):
    canvas = _bg_apartment(warmth=0.65, window_glow=0.85).copy()
    ch.draw_marvin(canvas, cx=int(CW * 0.58), cy=int(CH * 0.60), scale=int(CH * 0.165),
                   expression="relieved_hope", pose="de_pie", blink=blink)
    return canvas


def scene_12(t, t_abs=0.0):
    if t < 0.75:
        tt = t / 0.75
        blink = _is_blinking(t_abs, phase=2.2)
        canvas = cached(("s12", blink), lambda: _scene12_canvas(blink))
        frame = cam.path_camera(canvas, W, H, tt, [
            (0.0, cam.RENDER_SCALE * 1.0, 0.55, 0.5),
            (1.0, cam.RENDER_SCALE * 0.82, 0.55, 0.5),
        ], drift_seed=13).convert("RGBA")
        sc.add_snow(frame, W, H, t_abs, seed=1, n=14)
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
        tag1a, tag1b = "FELIZ NAVIDAD,", "MIGRANTE."
        tag2 = "\u201cLa distancia separa los cuerpos,"
        tag3 = "pero nunca el amor de una familia.\u201d"
        heart_fnt = tr.font(int(H * 0.042))
        for txt, fnt, col, yfrac in [
            (tag1a, heart_fnt, (245, 220, 180, a), 0.40),
            (tag1b, heart_fnt, (245, 220, 180, a), 0.455),
            (tag2, tr.font(int(H * 0.028), bold=False), (235, 235, 230, a), 0.53),
            (tag3, tr.font(int(H * 0.028), bold=False), (235, 235, 230, a), 0.565),
        ]:
            w = od.textlength(txt, font=fnt)
            od.text((W / 2 - w / 2, H * yfrac), txt, font=fnt, fill=col)
        return frame.convert("RGB")
