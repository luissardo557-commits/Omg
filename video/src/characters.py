"""
Personajes vectoriales de la producción "Guardamos tu lugar" — v2.
Dibujo 100% procedural con PIL (sin imágenes generadas por IA).

v2: anatomía más natural (cuello con sombra, hombros en trapecio,
manos, piernas para pose de pie), cabello con mechones, cejas curvas,
nariz sutil, sombreado de ropa en degradado, sombra de contacto en el
piso, y soporte de parpadeo (blink) para variar los frames cacheados.

Cada personaje se dibuja centrado en (cx, cy) con una altura de
referencia `scale` (alto aproximado en px). Las expresiones se
seleccionan por nombre y controlan cejas, ojos, lágrimas y boca.
"""

import math
from PIL import Image, ImageDraw
from . import draw_utils as du

# ---------------------------------------------------------------------------
# Paletas (coinciden con la dirección artística aprobada)
# ---------------------------------------------------------------------------

MARVIN = {
    "piel": (201, 139, 94, 255),
    "piel_sombra": (176, 118, 78, 255),
    "sudadera": (58, 74, 92, 255),
    "sudadera_sombra": (38, 50, 64, 255),
    "jeans": (54, 66, 84, 255),
    "jeans_sombra": (40, 50, 64, 255),
    "tenis": (242, 242, 239, 255),
    "cabello": (28, 26, 23, 255),
    "cabello_luz": (54, 48, 42, 255),
}

MAMA = {
    "piel": (185, 122, 84, 255),
    "piel_sombra": (160, 102, 68, 255),
    "blusa": (166, 52, 59, 255),
    "blusa_sombra": (124, 36, 42, 255),
    "delantal": (242, 233, 216, 255),
    "falda": (110, 70, 44, 255),
    "falda_sombra": (86, 54, 34, 255),
    "cabello": (43, 36, 32, 255),
    "cabello_luz": (64, 54, 48, 255),
    "cabello_canas": (120, 110, 100, 255),
}

IRIS = (58, 36, 22, 255)
BLANCO_OJO = (250, 248, 244, 255)
LAGRIMA = (167, 214, 235, 220)

# esquinas redondeadas solo abajo, para sombras de torso sin "efecto cojín"
BOTTOM_CORNERS = (False, False, True, True)
TOP_CORNERS = (True, True, False, False)


# ---------------------------------------------------------------------------
# Piezas reutilizables
# ---------------------------------------------------------------------------

def _eye(draw, cx, cy, w, h, mood, blink=False):
    """mood: 'normal' | 'soft_sad' | 'droop' | 'wide'"""
    if blink:
        draw.line([(cx - w, cy + h * 0.1), (cx - w * 0.3, cy - h * 0.15),
                   (cx + w * 0.3, cy - h * 0.15), (cx + w, cy + h * 0.1)],
                  fill=(60, 44, 36, 255), width=max(2, int(h * 0.35)), joint="curve")
        return

    draw.ellipse([cx - w, cy - h, cx + w, cy + h], fill=BLANCO_OJO)

    iris_r = h * (0.62 if mood != "wide" else 0.72)
    iris_cy = cy + h * 0.08
    draw.ellipse([cx - iris_r, iris_cy - iris_r, cx + iris_r, iris_cy + iris_r], fill=IRIS)
    pupil_r = iris_r * 0.42
    draw.ellipse(
        [cx - pupil_r, iris_cy - pupil_r, cx + pupil_r, iris_cy + pupil_r],
        fill=(10, 8, 6, 255),
    )
    gl = iris_r * 0.28
    draw.ellipse(
        [cx - gl * 1.6, iris_cy - gl * 1.8, cx - gl * 0.4, iris_cy - gl * 0.4],
        fill=(255, 255, 255, 230),
    )

    # párpado inferior (línea suave) para dar profundidad al ojo
    draw.arc([cx - w * 1.02, cy - h * 0.3, cx + w * 1.02, cy + h * 1.3], 15, 165,
              fill=(150, 120, 100, 140), width=max(1, int(h * 0.12)))

    if mood in ("soft_sad", "droop"):
        droop = h * (0.5 if mood == "droop" else 0.32)
        draw.pieslice(
            [cx - w * 1.05, cy - h - droop, cx + w * 1.05, cy - h + droop * 0.4],
            0, 180, fill=(32, 26, 22, 255),
        )


def _eyebrow(draw, cx, cy, length, side, mood, color, width):
    """side: -1 (izquierda) | 1 (derecha). mood: 'relaxed' | 'worried' | 'raised'"""
    inner_lift = 0
    arch = length * 0.16
    if mood == "worried":
        inner_lift = width * 1.7
        arch = length * 0.08
    elif mood == "raised":
        cy -= width * 1.3
        arch = length * 0.26

    x_in = cx - side * length / 2
    x_out = cx + side * length / 2
    y_in = cy - inner_lift
    y_out = cy + (inner_lift * 0.25 if mood == "worried" else 0)
    x_mid = (x_in + x_out) / 2
    y_mid = min(y_in, y_out) - arch
    draw.line([(x_in, y_in), (x_mid, y_mid), (x_out, y_out)],
              fill=color, width=width, joint="curve")


def _nose(draw, cx, cy, size, color):
    draw.line([(cx - size * 0.06, cy - size * 0.5), (cx - size * 0.3, cy + size * 0.38)],
              fill=color, width=max(1, int(size * 0.12)), joint="curve")
    draw.arc([cx - size * 0.42, cy + size * 0.22, cx - size * 0.02, cy + size * 0.62],
              200, 340, fill=color, width=max(1, int(size * 0.09)))


def _mouth(draw, cx, cy, w, mood, color=(90, 46, 40, 255), width=6):
    """
    mood: 'soft_smile' | 'forced_smile' | 'neutral' | 'sad_down' |
          'trembling_open' | 'small_open_sad' | 'warm_open_smile'
    """
    if mood == "soft_smile":
        draw.arc([cx - w, cy - w * 0.5, cx + w, cy + w * 0.9], 15, 165, fill=color, width=width)
        draw.arc([cx - w * 0.75, cy - w * 0.25, cx + w * 0.75, cy + w * 0.55], 20, 160,
                  fill=tuple(min(255, c + 30) for c in color[:3]) + (120,), width=max(1, width // 3))
    elif mood == "forced_smile":
        draw.arc([cx - w, cy - w * 0.25, cx + w, cy + w * 0.55], 25, 155, fill=color, width=width)
    elif mood == "warm_open_smile":
        draw.pieslice([cx - w, cy - w * 0.1, cx + w, cy + w * 1.1], 10, 170, fill=(255, 255, 255, 235))
        draw.arc([cx - w, cy - w * 0.1, cx + w, cy + w * 1.1], 10, 170, fill=color, width=width)
    elif mood == "neutral":
        draw.line([(cx - w * 0.8, cy), (cx + w * 0.8, cy)], fill=color, width=width)
    elif mood == "sad_down":
        draw.arc([cx - w, cy - w * 0.7, cx + w, cy + w * 0.35], 200, 340, fill=color, width=width)
    elif mood == "small_open_sad":
        draw.ellipse([cx - w * 0.45, cy - w * 0.35, cx + w * 0.45, cy + w * 0.35], fill=color)
    elif mood == "trembling_open":
        draw.ellipse([cx - w * 0.55, cy - w * 0.3, cx + w * 0.55, cy + w * 0.55], fill=(60, 28, 24, 255))


def _tear(draw, cx, cy, size):
    draw.polygon(
        [
            (cx, cy - size),
            (cx + size * 0.55, cy + size * 0.35),
            (cx, cy + size * 1.3),
            (cx - size * 0.55, cy + size * 0.35),
        ],
        fill=LAGRIMA,
    )


def _ear(draw, cx, cy, r, color, shadow):
    draw.ellipse([cx - r * 0.55, cy - r, cx + r * 0.55, cy + r], fill=color)
    draw.arc([cx - r * 0.4, cy - r * 0.7, cx + r * 0.3, cy + r * 0.6], 200, 20,
              fill=shadow, width=max(1, int(r * 0.14)))


def _shaded_torso(draw, cx, body_top, torso_w, torso_h, radius, color, shadow_color):
    """Torso con una silueta en trapecio suave (hombros) + sombra inferior."""
    shoulder_w = torso_w * 1.08
    poly = [
        (cx - shoulder_w / 2, body_top + torso_h * 0.1),
        (cx - torso_w / 2, body_top + torso_h * 0.02),
        (cx + torso_w / 2, body_top + torso_h * 0.02),
        (cx + shoulder_w / 2, body_top + torso_h * 0.1),
        (cx + torso_w / 2, body_top + torso_h),
        (cx - torso_w / 2, body_top + torso_h),
    ]
    draw.polygon(poly, fill=color)
    draw.rounded_rectangle(
        [cx - torso_w / 2, body_top, cx + torso_w / 2, body_top + torso_h * 0.18],
        radius=radius * 0.5, fill=color,
    )
    draw.rounded_rectangle(
        [cx - torso_w / 2, body_top + torso_h * 0.6, cx + torso_w / 2, body_top + torso_h],
        radius=radius, corners=BOTTOM_CORNERS, fill=shadow_color,
    )
    # luz sutil al centro (da volumen sin degradado costoso)
    hi_w = torso_w * 0.22
    draw.rounded_rectangle(
        [cx - hi_w / 2, body_top + torso_h * 0.08, cx + hi_w / 2, body_top + torso_h * 0.5],
        radius=hi_w * 0.4,
        fill=tuple(min(255, c + 14) for c in color[:3]) + (90,),
    )


def _contact_shadow(draw, cx, base_y, w):
    draw.ellipse([cx - w * 0.55, base_y - w * 0.07, cx + w * 0.55, base_y + w * 0.07],
                 fill=(0, 0, 0, 70))


def _legs(draw, cx, top_y, h, spread, pants_color, pants_shadow, shoe_color):
    leg_w = spread * 0.36
    for side in (-1, 1):
        lx = cx + side * spread * 0.42
        draw.rounded_rectangle([lx - leg_w / 2, top_y, lx + leg_w / 2, top_y + h],
                                radius=leg_w * 0.35, fill=pants_color)
        draw.rounded_rectangle(
            [lx - leg_w / 2, top_y + h * 0.55, lx + leg_w / 2, top_y + h],
            radius=leg_w * 0.35, corners=BOTTOM_CORNERS, fill=pants_shadow,
        )
        draw.rounded_rectangle([lx - leg_w * 0.62, top_y + h - leg_w * 0.2,
                                 lx + leg_w * 0.62, top_y + h + leg_w * 0.32],
                                radius=leg_w * 0.3, fill=shoe_color)
    return top_y + h + leg_w * 0.32


def _hand(draw, cx, cy, r, color):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


# ---------------------------------------------------------------------------
# MARVIN
# ---------------------------------------------------------------------------

def draw_marvin(img, cx, cy, scale, expression="neutral_nostalgic", pose="sentado",
                head_tilt=0, look=(0, 0), blink=False):
    """
    expression: 'neutral_nostalgic' | 'soft_sad' | 'forced_smile' |
                'crying_silent' | 'surprised_soft' | 'vulnerable_confessing' |
                'relieved_hope'
    pose: 'sentado' | 'de_pie' | 'telefono_oreja' | 'mirando_ventana'
    """
    draw = ImageDraw.Draw(img, "RGBA")
    c = MARVIN
    head_r = scale * 0.5
    body_top = cy + head_r * 0.64

    torso_w = scale * 0.92
    torso_h = scale * 1.3
    arm_w = scale * 0.27

    base_y = body_top + torso_h
    if pose == "de_pie":
        base_y = _legs(draw, cx, body_top + torso_h * 0.92, scale * 0.62, torso_w,
                        c["jeans"], c["jeans_sombra"], c["tenis"])
    _contact_shadow(draw, cx, base_y + scale * 0.04, torso_w * 1.5)

    # brazos (trapecio con mano redondeada en la punta)
    if pose == "telefono_oreja":
        draw.polygon([
            (cx - torso_w / 2 - arm_w * 0.1, body_top + torso_h * 0.08),
            (cx - torso_w / 2 + arm_w * 0.5, body_top + torso_h * 0.05),
            (cx - torso_w / 2 - arm_w * 0.3, body_top + torso_h * 0.75),
            (cx - torso_w / 2 - arm_w * 0.95, body_top + torso_h * 0.7),
        ], fill=c["sudadera"])
        _hand(draw, cx - torso_w / 2 - arm_w * 0.6, body_top + torso_h * 0.78, arm_w * 0.32, c["piel"])
        # brazo derecho doblado hacia la oreja (sosteniendo el teléfono)
        draw.polygon([
            (cx + torso_w / 2 - arm_w * 0.5, body_top + torso_h * 0.05),
            (cx + torso_w / 2 + arm_w * 0.15, body_top + torso_h * 0.0),
            (cx + torso_w / 2 + arm_w * 0.55, body_top - torso_h * 0.18),
            (cx + torso_w / 2 - arm_w * 0.1, body_top - torso_h * 0.2),
        ], fill=c["sudadera"])
        _hand(draw, cx + torso_w / 2 + arm_w * 0.3, body_top - torso_h * 0.2, arm_w * 0.34, c["piel"])
    else:
        for side in (-1, 1):
            sx = cx + side * (torso_w / 2 + arm_w * 0.15)
            draw.rounded_rectangle(
                [sx - arm_w * 0.5, body_top + scale * 0.1, sx + arm_w * 0.5, body_top + torso_h * 0.92],
                radius=arm_w / 2, fill=c["sudadera"],
            )
            _hand(draw, sx, body_top + torso_h * 0.92, arm_w * 0.42, c["piel"])

    _shaded_torso(draw, cx, body_top, torso_w, torso_h, scale * 0.24, c["sudadera"], c["sudadera_sombra"])
    # cuello de la sudadera
    draw.arc([cx - scale * 0.2, body_top - scale * 0.08, cx + scale * 0.2, body_top + scale * 0.12],
              0, 180, fill=c["sudadera_sombra"], width=max(3, int(scale * 0.04)))

    # cuello (con sombra lateral para dar volumen)
    neck_top = cy + head_r * 0.40
    draw.rectangle([cx - scale * 0.13, neck_top, cx + scale * 0.13, body_top + 6], fill=c["piel"])
    draw.rectangle([cx + scale * 0.02, neck_top, cx + scale * 0.13, body_top + 6], fill=c["piel_sombra"])

    # orejas (detrás del cabello)
    hx = cx + head_tilt * scale * 0.12
    _ear(draw, hx - head_r * 0.94, cy + head_r * 0.08, head_r * 0.22, c["piel"], c["piel_sombra"])
    _ear(draw, hx + head_r * 0.94, cy + head_r * 0.08, head_r * 0.22, c["piel"], c["piel_sombra"])

    # cabeza (ligeramente ovalada)
    draw.ellipse([hx - head_r, cy - head_r * 1.03, hx + head_r, cy + head_r * 1.03], fill=c["piel"])
    # sombra lateral sutil de mejilla (lado opuesto a la luz de ventana)
    draw.pieslice([hx + head_r * 0.15, cy - head_r, hx + head_r * 1.15, cy + head_r],
                   260, 100, fill=c["piel_sombra"][:3] + (55,))

    # cabello: casquete con borde de flequillo suave (muy por encima de las
    # cejas, para no interferir con la expresión) + laterales cortos
    draw.pieslice(
        [hx - head_r * 1.05, cy - head_r * 1.15, hx + head_r * 1.05, cy + head_r * 0.05],
        180, 360, fill=c["cabello"],
    )
    fringe_y = cy - head_r * 0.46
    fpts = [(hx - head_r * 1.0, fringe_y)]
    n_waves = 5
    for i in range(1, n_waves + 1):
        fx = hx - head_r * 1.0 + head_r * 2.0 * (i / n_waves)
        wobble = head_r * 0.05 * (1 if i % 2 == 0 else -1)
        fpts.append((fx, fringe_y + wobble))
    fpts += [(hx + head_r * 1.0, cy - head_r * 1.15), (hx - head_r * 1.0, cy - head_r * 1.15)]
    draw.polygon(fpts, fill=c["cabello"])
    draw.line([(hx - head_r * 0.6, cy - head_r * 0.95), (hx + head_r * 0.3, cy - head_r * 1.1)],
              fill=c["cabello_luz"], width=max(2, int(head_r * 0.05)))
    draw.rounded_rectangle(
        [hx - head_r * 1.05, cy - head_r * 0.5, hx - head_r * 0.86, cy - head_r * 0.08],
        radius=head_r * 0.08, fill=c["cabello"],
    )
    draw.rounded_rectangle(
        [hx + head_r * 0.86, cy - head_r * 0.5, hx + head_r * 1.05, cy - head_r * 0.08],
        radius=head_r * 0.08, fill=c["cabello"],
    )

    eye_y = cy - head_r * 0.05
    eye_dx = head_r * 0.40
    eye_w = head_r * 0.19
    eye_h = head_r * 0.15
    look_dx, look_dy = look

    moods = {
        "neutral_nostalgic": dict(eye="soft_sad", brow="worried", mouth="neutral", tear=False),
        "soft_sad": dict(eye="soft_sad", brow="worried", mouth="sad_down", tear=False),
        "forced_smile": dict(eye="soft_sad", brow="worried", mouth="forced_smile", tear=True),
        "crying_silent": dict(eye="droop", brow="worried", mouth="small_open_sad", tear=True),
        "surprised_soft": dict(eye="wide", brow="raised", mouth="small_open_sad", tear=False),
        "vulnerable_confessing": dict(eye="droop", brow="worried", mouth="trembling_open", tear=True),
        "relieved_hope": dict(eye="normal", brow="relaxed", mouth="soft_smile", tear=False),
    }
    m = moods.get(expression, moods["neutral_nostalgic"])

    _nose(draw, hx, cy + head_r * 0.2, head_r * 0.22, c["piel_sombra"][:3] + (160,))

    for side in (-1, 1):
        ex = hx + side * eye_dx + look_dx * head_r * 0.08
        _eye(draw, ex, eye_y + look_dy * head_r * 0.05, eye_w, eye_h, m["eye"], blink=blink)
        _eyebrow(draw, ex, eye_y - eye_h * 2.1, head_r * 0.40, side,
                 m["brow"], color=(20, 18, 15, 255), width=max(3, int(head_r * 0.075)))
        if m["tear"] and not blink:
            _tear(draw, ex, eye_y + eye_h * 1.3, head_r * 0.13)

    _mouth(draw, hx, cy + head_r * 0.55, head_r * 0.32, m["mouth"])


# ---------------------------------------------------------------------------
# MAMÁ
# ---------------------------------------------------------------------------

def draw_mama(img, cx, cy, scale, expression="happy_bright", pose="de_pie", head_tilt=0,
              blink=False):
    """expression: 'happy_bright' | 'warm_tender' | 'firm_loving' | 'attentive'"""
    draw = ImageDraw.Draw(img, "RGBA")
    c = MAMA
    head_r = scale * 0.5
    body_top = cy + head_r * 0.6

    torso_w = scale * 1.0
    torso_h = scale * 1.25

    base_y = body_top + torso_h
    if pose in ("de_pie", "cocina"):
        base_y = _legs(draw, cx, body_top + torso_h * 0.9, scale * 0.5, torso_w * 1.05,
                        c["falda"], c["falda_sombra"], (74, 50, 34, 255))
    _contact_shadow(draw, cx, base_y + scale * 0.04, torso_w * 1.55)

    arm_w = scale * 0.26
    for side in (-1, 1):
        sx = cx + side * (torso_w / 2 + arm_w * 0.12)
        draw.rounded_rectangle(
            [sx - arm_w * 0.5, body_top + scale * 0.08, sx + arm_w * 0.5, body_top + torso_h * 0.85],
            radius=arm_w / 2, fill=c["blusa"],
        )
        _hand(draw, sx, body_top + torso_h * 0.85, arm_w * 0.4, c["piel"])

    _shaded_torso(draw, cx, body_top, torso_w, torso_h, scale * 0.26, c["blusa"], c["blusa_sombra"])

    if pose == "cocina":
        draw.polygon([
            (cx - torso_w * 0.3, body_top + torso_h * 0.16),
            (cx + torso_w * 0.3, body_top + torso_h * 0.16),
            (cx + torso_w * 0.25, body_top + torso_h),
            (cx - torso_w * 0.25, body_top + torso_h),
        ], fill=c["delantal"])
        draw.line([(cx - torso_w * 0.3, body_top + torso_h * 0.16),
                   (cx - torso_w * 0.46, body_top + torso_h * 0.02)],
                  fill=c["delantal"], width=max(2, int(scale * 0.03)))
        draw.line([(cx + torso_w * 0.3, body_top + torso_h * 0.16),
                   (cx + torso_w * 0.46, body_top + torso_h * 0.02)],
                  fill=c["delantal"], width=max(2, int(scale * 0.03)))

    neck_top = cy + head_r * 0.36
    draw.rectangle([cx - scale * 0.14, neck_top, cx + scale * 0.14, body_top + 6], fill=c["piel"])
    draw.rectangle([cx + scale * 0.03, neck_top, cx + scale * 0.14, body_top + 6], fill=c["piel_sombra"])

    hx = cx + head_tilt * scale * 0.1
    _ear(draw, hx - head_r * 0.96, cy + head_r * 0.1, head_r * 0.2, c["piel"], c["piel_sombra"])
    # arete
    draw.ellipse([hx - head_r * 0.99, cy + head_r * 0.22, hx - head_r * 0.87, cy + head_r * 0.38],
                 fill=(230, 180, 90, 255))

    draw.ellipse([hx - head_r, cy - head_r * 1.02, hx + head_r, cy + head_r * 1.02], fill=c["piel"])
    draw.pieslice([hx + head_r * 0.15, cy - head_r, hx + head_r * 1.1, cy + head_r],
                   260, 100, fill=c["piel_sombra"][:3] + (50,))

    # cabello largo con mechones y una mecha canosa
    draw.pieslice(
        [hx - head_r * 1.1, cy - head_r * 1.1, hx + head_r * 1.1, cy + head_r * 0.2],
        180, 360, fill=c["cabello"],
    )
    draw.polygon([
        (hx - head_r * 1.14, cy - head_r * 0.1),
        (hx - head_r * 0.82, cy - head_r * 0.25),
        (hx - head_r * 0.78, cy + head_r * 1.1),
        (hx - head_r * 1.08, cy + head_r * 1.0),
    ], fill=c["cabello"])
    draw.polygon([
        (hx + head_r * 1.14, cy - head_r * 0.1),
        (hx + head_r * 0.82, cy - head_r * 0.25),
        (hx + head_r * 0.78, cy + head_r * 1.1),
        (hx + head_r * 1.08, cy + head_r * 1.0),
    ], fill=c["cabello"])
    for wy in (0.1, 0.45, 0.78):
        draw.arc([hx - head_r * 1.12, cy + head_r * wy - head_r * 0.12,
                   hx - head_r * 0.8, cy + head_r * wy + head_r * 0.12],
                  200, 340, fill=c["cabello_luz"], width=max(1, int(head_r * 0.04)))
    draw.line([(hx - head_r * 0.7, cy - head_r * 0.85), (hx - head_r * 0.3, cy - head_r * 1.02)],
              fill=c["cabello_canas"], width=max(2, int(head_r * 0.045)))

    eye_y = cy - head_r * 0.05
    eye_dx = head_r * 0.40
    eye_w = head_r * 0.19
    eye_h = head_r * 0.15

    moods = {
        "happy_bright": dict(eye="normal", brow="relaxed", mouth="warm_open_smile"),
        "warm_tender": dict(eye="soft_sad", brow="relaxed", mouth="soft_smile"),
        "firm_loving": dict(eye="normal", brow="relaxed", mouth="soft_smile"),
        "attentive": dict(eye="wide", brow="raised", mouth="neutral"),
    }
    m = moods.get(expression, moods["happy_bright"])

    _nose(draw, hx, cy + head_r * 0.18, head_r * 0.2, c["piel_sombra"][:3] + (150,))

    for side in (-1, 1):
        ex = hx + side * eye_dx
        _eye(draw, ex, eye_y, eye_w, eye_h, m["eye"], blink=blink)
        _eyebrow(draw, ex, eye_y - eye_h * 2.1, head_r * 0.38, side,
                 m["brow"], color=(30, 24, 20, 255), width=max(3, int(head_r * 0.065)))

    _mouth(draw, hx, cy + head_r * 0.53, head_r * 0.32, m["mouth"], color=(110, 40, 36, 255))
