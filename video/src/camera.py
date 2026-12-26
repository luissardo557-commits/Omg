"""Cámara virtual: efecto Ken Burns (zoom/paneo) sobre un lienzo más grande
que el cuadro final, para simular movimiento de cámara sin redibujar
el vector en cada frame.
"""
from PIL import Image

RENDER_SCALE = 1.6  # el lienzo de cada escena se dibuja 1.6x más grande que el cuadro final


def canvas_size(W, H):
    return int(W * RENDER_SCALE), int(H * RENDER_SCALE)


def crop_camera(canvas, W, H, zoom, pan_x=0.5, pan_y=0.5):
    """
    zoom: 1.0 = se ve todo el lienzo (plano más abierto posible).
          RENDER_SCALE = encuadre "normal" (1:1 con el cuadro final).
          > RENDER_SCALE = acercamiento (primer plano).
    pan_x, pan_y: 0..1, posición del centro de la ventana de cámara
                  dentro del lienzo (0.5 = centrado).
    """
    cw, ch = canvas.size
    zoom = max(0.6, zoom)
    win_w = cw / zoom
    win_h = ch / zoom
    max_x = max(0.0, cw - win_w)
    max_y = max(0.0, ch - win_h)
    cx = pan_x * cw
    cy = pan_y * ch
    x0 = min(max(cx - win_w / 2, 0), max_x)
    y0 = min(max(cy - win_h / 2, 0), max_y)
    box = (x0, y0, x0 + win_w, y0 + win_h)
    crop = canvas.crop(box)
    return crop.resize((W, H), Image.LANCZOS)


def ease_in_out(t):
    import math
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def lerp(a, b, t):
    return a + (b - a) * t
