"""
Personajes vectoriales de la producción "Guardamos tu lugar".
Dibujo 100% procedural con PIL (sin imágenes generadas por IA).

Cada personaje se dibuja centrado en (cx, cy) con una altura de
referencia `scale` (alto aproximado en px). Las expresiones se
seleccionan por nombre y controlan cejas, ojos, lágrimas y boca.
"""

import math
from PIL import ImageDraw

# ---------------------------------------------------------------------------
# Paletas (coinciden con la dirección artística aprobada)
# ---------------------------------------------------------------------------

MARVIN = {
    "piel": (201, 139, 94, 255),
    "sudadera": (58, 74, 92, 255),
    "sudadera_sombra": (44, 58, 74, 255),
    "jeans": (66, 90, 115, 255),
    "tenis": (242, 242, 239, 255),
    "cabello": (28, 26, 23, 255),
}

MAMA = {
    "piel": (185, 122, 84, 255),
    "blusa": (166, 52, 59, 255),
    "blusa_sombra": (134, 40, 46, 255),
    "delantal": (242, 233, 216, 255),
    "cabello": (43, 36, 32, 255),
    "cabello_canas": (90, 82, 76, 255),
}

IRIS = (58, 36, 22, 255)
BLANCO_OJO = (250, 248, 244, 255)
LAGRIMA = (167, 214, 235, 220)

# esquinas redondeadas solo abajo, para sombras de torso sin "efecto cojín"
BOTTOM_CORNERS = (False, False, True, True)


def _eye(draw, cx, cy, w, h, mood):
    """mood: 'normal' | 'soft_sad' | 'droop' | 'wide'"""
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

    if mood in ("soft_sad", "droop"):
        # párpado superior caído: una sombra que cubre parte del ojo
        droop = h * (0.45 if mood == "droop" else 0.3)
        draw.pieslice(
            [cx - w * 1.05, cy - h - droop, cx + w * 1.05, cy - h + droop * 0.4],
            0, 180, fill=(32, 26, 22, 255),
        )


def _eyebrow(draw, cx, cy, length, side, mood, color, width):
    """side: -1 (izquierda) | 1 (derecha). mood: 'relaxed' | 'worried' | 'raised'"""
    inner_lift = 0
    if mood == "worried":
        inner_lift = width * 1.6
    elif mood == "raised":
        cy -= width * 1.2

    # extremo interior (hacia el centro del rostro) más alto que el exterior
    x_in = cx - side * length / 2
    x_out = cx + side * length / 2
    y_in = cy - inner_lift
    y_out = cy + (inner_lift * 0.25 if mood == "worried" else 0)
    draw.line([(x_in, y_in), (x_out, y_out)], fill=color, width=width)


def _mouth(draw, cx, cy, w, mood, color=(90, 46, 40, 255), width=6):
    """
    mood: 'soft_smile' | 'forced_smile' | 'neutral' | 'sad_down' |
          'trembling_open' | 'small_open_sad' | 'warm_open_smile'
    """
    if mood == "soft_smile":
        draw.arc([cx - w, cy - w * 0.5, cx + w, cy + w * 0.9], 15, 165, fill=color, width=width)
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


def _torso(draw, cx, body_top, torso_w, torso_h, radius, color, shadow_color):
    draw.rounded_rectangle(
        [cx - torso_w / 2, body_top, cx + torso_w / 2, body_top + torso_h],
        radius=radius, fill=color,
    )
    draw.rounded_rectangle(
        [cx - torso_w / 2, body_top + torso_h * 0.62, cx + torso_w / 2, body_top + torso_h],
        radius=radius, corners=BOTTOM_CORNERS, fill=shadow_color,
    )


# ---------------------------------------------------------------------------
# MARVIN
# ---------------------------------------------------------------------------

def draw_marvin(img, cx, cy, scale, expression="neutral_nostalgic", pose="sentado",
                head_tilt=0, look=(0, 0)):
    """
    expression: 'neutral_nostalgic' | 'soft_sad' | 'forced_smile' |
                'crying_silent' | 'surprised_soft' | 'vulnerable_confessing' |
                'relieved_hope'
    pose: 'sentado' | 'de_pie' | 'telefono_oreja' | 'mirando_ventana'
    """
    draw = ImageDraw.Draw(img, "RGBA")
    c = MARVIN
    head_r = scale * 0.5
    body_top = cy + head_r * 0.62

    torso_w = scale * 0.95
    torso_h = scale * 1.35
    arm_w = scale * 0.3

    if pose == "telefono_oreja":
        draw.rounded_rectangle(
            [cx - torso_w / 2 - arm_w * 0.65, body_top + scale * 0.12,
             cx - torso_w / 2 + arm_w * 0.35, body_top + torso_h * 0.95],
            radius=arm_w / 2, fill=c["sudadera"],
        )
        draw.rounded_rectangle(
            [cx + torso_w / 2 - arm_w * 0.35, body_top - scale * 0.12,
             cx + torso_w / 2 + arm_w * 0.65, body_top + torso_h * 0.5],
            radius=arm_w / 2, fill=c["sudadera"],
        )
    else:
        draw.rounded_rectangle(
            [cx - torso_w / 2 - arm_w * 0.65, body_top + scale * 0.12,
             cx - torso_w / 2 + arm_w * 0.35, body_top + torso_h * 0.95],
            radius=arm_w / 2, fill=c["sudadera"],
        )
        draw.rounded_rectangle(
            [cx + torso_w / 2 - arm_w * 0.35, body_top + scale * 0.12,
             cx + torso_w / 2 + arm_w * 0.65, body_top + torso_h * 0.95],
            radius=arm_w / 2, fill=c["sudadera"],
        )

    _torso(draw, cx, body_top, torso_w, torso_h, scale * 0.26, c["sudadera"], c["sudadera_sombra"])

    # cuello
    draw.rectangle([cx - scale * 0.14, cy + head_r * 0.42, cx + scale * 0.14, body_top + 6],
                    fill=c["piel"])

    # cabeza (tono plano, sin línea de sombra que corte la cara)
    hx = cx + head_tilt * scale * 0.12
    draw.ellipse([hx - head_r, cy - head_r, hx + head_r, cy + head_r], fill=c["piel"])

    # cabello corto: solo un casquete superior, sin patillas que invadan el rostro
    draw.pieslice(
        [hx - head_r * 1.04, cy - head_r * 1.12, hx + head_r * 1.04, cy + head_r * 0.08],
        180, 360, fill=c["cabello"],
    )
    draw.rounded_rectangle(
        [hx - head_r * 1.04, cy - head_r * 0.55, hx - head_r * 0.82, cy - head_r * 0.05],
        radius=head_r * 0.1, fill=c["cabello"],
    )
    draw.rounded_rectangle(
        [hx + head_r * 0.82, cy - head_r * 0.55, hx + head_r * 1.04, cy - head_r * 0.05],
        radius=head_r * 0.1, fill=c["cabello"],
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

    for side in (-1, 1):
        ex = hx + side * eye_dx + look_dx * head_r * 0.08
        _eye(draw, ex, eye_y + look_dy * head_r * 0.05, eye_w, eye_h, m["eye"])
        _eyebrow(draw, ex, eye_y - eye_h * 2.1, head_r * 0.40, side,
                 m["brow"], color=(20, 18, 15, 255), width=max(3, int(head_r * 0.075)))
        if m["tear"]:
            _tear(draw, ex, eye_y + eye_h * 1.3, head_r * 0.13)

    _mouth(draw, hx, cy + head_r * 0.55, head_r * 0.32, m["mouth"])


# ---------------------------------------------------------------------------
# MAMÁ
# ---------------------------------------------------------------------------

def draw_mama(img, cx, cy, scale, expression="happy_bright", pose="de_pie", head_tilt=0):
    """expression: 'happy_bright' | 'warm_tender' | 'firm_loving' | 'attentive'"""
    draw = ImageDraw.Draw(img, "RGBA")
    c = MAMA
    head_r = scale * 0.5
    body_top = cy + head_r * 0.58

    torso_w = scale * 1.05
    torso_h = scale * 1.3
    _torso(draw, cx, body_top, torso_w, torso_h, scale * 0.28, c["blusa"], c["blusa_sombra"])

    if pose == "cocina":
        draw.rounded_rectangle(
            [cx - torso_w * 0.28, body_top + torso_h * 0.18, cx + torso_w * 0.28, body_top + torso_h],
            radius=scale * 0.1, fill=c["delantal"],
        )

    draw.rectangle([cx - scale * 0.15, cy + head_r * 0.38, cx + scale * 0.15, body_top + 6],
                    fill=c["piel"])

    hx = cx + head_tilt * scale * 0.1
    draw.ellipse([hx - head_r, cy - head_r, hx + head_r, cy + head_r], fill=c["piel"])

    # cabello largo hasta los hombros, enmarcando sin tapar el rostro
    draw.pieslice(
        [hx - head_r * 1.08, cy - head_r * 1.08, hx + head_r * 1.08, cy + head_r * 0.15],
        180, 360, fill=c["cabello"],
    )
    draw.rounded_rectangle(
        [hx - head_r * 1.12, cy - head_r * 0.15, hx - head_r * 0.88, cy + head_r * 1.05],
        radius=head_r * 0.12, fill=c["cabello"],
    )
    draw.rounded_rectangle(
        [hx + head_r * 0.88, cy - head_r * 0.15, hx + head_r * 1.12, cy + head_r * 1.05],
        radius=head_r * 0.12, fill=c["cabello"],
    )
    draw.line([(hx - head_r * 0.75, cy - head_r * 0.85), (hx - head_r * 0.35, cy - head_r * 1.0)],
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

    for side in (-1, 1):
        ex = hx + side * eye_dx
        _eye(draw, ex, eye_y, eye_w, eye_h, m["eye"])
        _eyebrow(draw, ex, eye_y - eye_h * 2.1, head_r * 0.38, side,
                 m["brow"], color=(30, 24, 20, 255), width=max(3, int(head_r * 0.065)))

    _mouth(draw, hx, cy + head_r * 0.53, head_r * 0.32, m["mouth"], color=(110, 40, 36, 255))

    # arete pequeño, a la altura de la oreja
    draw.ellipse([hx - head_r * 0.96, cy + head_r * 0.2, hx - head_r * 0.86, cy + head_r * 0.34],
                 fill=(230, 180, 90, 255))
