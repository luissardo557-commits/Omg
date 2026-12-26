"""Cámara virtual: efecto Ken Burns (zoom/paneo) sobre un lienzo más grande
que el cuadro final, para simular movimiento de cámara sin redibujar
el vector en cada frame.

v2: además del crop simple, soporta trayectorias de varios puntos clave
(path_camera) y un leve "micro-drift" orgánico tipo cámara en mano, para
que el movimiento se sienta menos mecánico/lineal.
"""
import math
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
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def lerp(a, b, t):
    return a + (b - a) * t


def micro_drift(t, seed=0, amp=0.006):
    """Pequeño desplazamiento orgánico (tipo cámara en mano) para que los
    planos estáticos no se sientan congelados. amp en fracción del lienzo."""
    ph = seed * 2.31
    dx = amp * (0.6 * math.sin(2 * math.pi * (0.11 * t + ph)) +
                0.4 * math.sin(2 * math.pi * (0.27 * t + ph * 1.7)))
    dy = amp * 0.7 * (0.5 * math.sin(2 * math.pi * (0.08 * t + ph * 0.6)) +
                       0.5 * math.sin(2 * math.pi * (0.19 * t + ph * 2.3)))
    return dx, dy


def path_camera(canvas, W, H, t, keyframes, drift_seed=None, drift_amp=0.006):
    """
    keyframes: lista de (t_frac, zoom, pan_x, pan_y), t_frac creciente de 0 a 1.
    Interpola con ease_in_out entre los dos puntos que encierran a `t`, y
    opcionalmente añade micro_drift para un movimiento más orgánico.
    """
    t = max(0.0, min(1.0, t))
    if len(keyframes) == 1:
        tf, zoom, pan_x, pan_y = keyframes[0]
    else:
        lo, hi = keyframes[0], keyframes[-1]
        for i in range(len(keyframes) - 1):
            if keyframes[i][0] <= t <= keyframes[i + 1][0]:
                lo, hi = keyframes[i], keyframes[i + 1]
                break
        t0, z0, x0, y0 = lo
        t1, z1, x1, y1 = hi
        local_t = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
        e = ease_in_out(local_t)
        zoom = lerp(z0, z1, e)
        pan_x = lerp(x0, x1, e)
        pan_y = lerp(y0, y1, e)

    if drift_seed is not None:
        dx, dy = micro_drift(t, seed=drift_seed, amp=drift_amp)
        pan_x += dx
        pan_y += dy

    return crop_camera(canvas, W, H, zoom, pan_x=pan_x, pan_y=pan_y)
