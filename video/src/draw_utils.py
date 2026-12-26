"""
Utilidades de dibujo vectorial para la fábrica de videos.
Todo se dibuja con PIL a una resolución más alta (supersampling)
y luego se reduce, para conseguir un acabado "vectorial" limpio,
sin usar ninguna imagen generada por IA.
"""

from PIL import Image, ImageDraw, ImageFilter
import math

SS = 2  # factor de supersampling (2x) para bordes suaves tipo vector


def new_canvas(w, h, color=(0, 0, 0, 0)):
    """Crea un lienzo a resolución supersampleada."""
    return Image.new("RGBA", (w * SS, h * SS), color)


def finish(canvas, w, h):
    """Reduce el lienzo supersampleado a la resolución final."""
    return canvas.resize((w, h), Image.LANCZOS)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    """Interpola entre dos colores RGB o RGBA (usa solo los canales RGB)."""
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def ease_in_out(t):
    """Easing suave para movimientos de cámara y gestos."""
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def vertical_gradient(canvas, box, top_color, bottom_color):
    """Rellena un rectángulo con degradado vertical."""
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    grad = Image.new("RGBA", (1, h), (0, 0, 0, 0))
    for y in range(h):
        t = y / h
        grad.putpixel((0, y), lerp_color(top_color, bottom_color, t) + (255,))
    grad = grad.resize((x1 - x0, h))
    canvas.paste(grad, (x0, y0))


def radial_glow(canvas, center, radius, color, intensity=160):
    """Dibuja un resplandor suave (para luces cálidas, ventanas, velas)."""
    cx, cy = center
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    steps = 24
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(intensity * (1 - i / steps) ** 2)
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (a,))
    glow = glow.filter(ImageFilter.GaussianBlur(radius * 0.15))
    canvas.alpha_composite(glow)


def rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def soft_shadow_ellipse(canvas, box, color=(0, 0, 0, 70), blur=18):
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse(box, fill=color)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(shadow)


def star_points(cx, cy, r_outer, r_inner, n=5, rotation=0):
    pts = []
    for i in range(n * 2):
        r = r_outer if i % 2 == 0 else r_inner
        ang = rotation + i * math.pi / n
        pts.append((cx + r * math.sin(ang), cy - r * math.cos(ang)))
    return pts
