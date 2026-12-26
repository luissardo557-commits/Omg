"""Overlays de texto: rótulo de título, subtítulos y burbuja de mensaje."""
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

_font_cache = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    return _font_cache[key]


def _wrap(draw, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_subtitle(img, text, bottom_frac=0.90, size_frac=0.030, max_w_frac=0.82,
                   color=(255, 255, 255, 255), speaker_tag=None):
    """Subtítulo corto, anclado por su borde inferior (deja libre el rostro)."""
    W, H = img.size
    draw = ImageDraw.Draw(img, "RGBA")
    fnt = font(int(H * size_frac))
    max_w = W * max_w_frac
    lines = _wrap(draw, text, fnt, max_w)[:2]  # máx. 2 líneas por cue
    line_h = int(H * size_frac * 1.32)
    total_h = line_h * len(lines) + (int(H * 0.018) if speaker_tag else 0)
    pad = int(H * 0.016)
    y0 = H * bottom_frac - total_h - pad
    widths = [draw.textlength(l, font=fnt) for l in lines]
    box_w = max(widths) if widths else 0

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(
        [W / 2 - box_w / 2 - pad * 1.6, y0 - pad,
         W / 2 + box_w / 2 + pad * 1.6, y0 + total_h + pad],
        radius=pad, fill=(10, 10, 12, 150),
    )
    img.alpha_composite(overlay)

    yy = y0
    if speaker_tag:
        tag_fnt = font(int(H * size_frac * 0.72))
        tw = draw.textlength(speaker_tag, font=tag_fnt)
        draw.text((W / 2 - tw / 2, yy - H * 0.004), speaker_tag,
                   font=tag_fnt, fill=(232, 184, 115, 255))
        yy += int(H * 0.03)

    for line in lines:
        w = draw.textlength(line, font=fnt)
        # borde suave para legibilidad
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            draw.text((W / 2 - w / 2 + dx, yy + dy), line, font=fnt, fill=(0, 0, 0, 180))
        draw.text((W / 2 - w / 2, yy), line, font=fnt, fill=color)
        yy += line_h


def draw_title_banner(img, text, alpha=1.0, y_frac=0.955):
    """Rótulo inferior discreto: 'La Navidad de muchos inmigrantes'."""
    if alpha <= 0:
        return
    W, H = img.size
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    fnt = font(int(H * 0.028))
    tw = od.textlength(text, font=fnt)
    pad = int(H * 0.014)
    y0 = H * y_frac
    a = int(255 * alpha)
    od.rounded_rectangle(
        [W / 2 - tw / 2 - pad * 1.5, y0 - pad, W / 2 + tw / 2 + pad * 1.5, y0 + int(H * 0.028) + pad],
        radius=10, fill=(0, 0, 0, int(140 * alpha)),
    )
    od.text((W / 2 - tw / 2, y0), text, font=fnt, fill=(245, 245, 240, a))
    img.alpha_composite(overlay)


def draw_phone_message(img, lines_revealed, cx_frac=0.5, cy_frac=0.42, width_frac=0.72):
    """Burbuja de mensaje de texto (notificación de la hermana)."""
    W, H = img.size
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    fnt = font(int(H * 0.032), bold=False)
    tag_fnt = font(int(H * 0.026))
    max_w = W * width_frac

    all_lines = []
    for raw in lines_revealed:
        all_lines.extend(_wrap(od, raw, fnt, max_w - int(W * 0.06)))

    line_h = int(H * 0.044)
    box_h = line_h * len(all_lines) + int(H * 0.09)
    box_w = max_w
    x0 = W * cx_frac - box_w / 2
    y0 = H * cy_frac - box_h / 2

    od.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=int(H * 0.02),
                          fill=(248, 246, 240, 240))
    od.rounded_rectangle([x0, y0, x0 + box_w, y0 + int(H * 0.045)], radius=int(H * 0.02),
                          fill=(200, 60, 50, 255))
    od.text((x0 + int(W * 0.03), y0 + int(H * 0.008)), "Mensaje de tu hermana",
             font=tag_fnt, fill=(255, 255, 255, 255))

    yy = y0 + int(H * 0.065)
    for line in all_lines:
        od.text((x0 + int(W * 0.03), yy), line, font=fnt, fill=(40, 36, 32, 255))
        yy += line_h

    img.alpha_composite(overlay)
