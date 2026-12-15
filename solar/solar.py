# "Cómo funciona un panel solar": escenas 3D en estilo caricatura saturado. Cada problema → solución agrega una pieza
# del sistema (celda, panel, techo, inversor, tablero, red, batería) y el sistema se va armando en pantalla.
# Uso: blender -b -P solar.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sahara')); sys.path.insert(0, os.path.join(HERE, '..', 'globos'))
import bpy, math, random
from mathutils import Vector
import lib3d
from lib3d import *
from people import Person
import globos as GB
from globos import look, plight, tree, clouds, eb

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT = argv[0]; OUT = argv[1]
RESX = int(argv[2]) if len(argv) > 2 else 540
FSTART = int(argv[3]) if len(argv) > 3 else 0
FEND = int(argv[4]) if len(argv) > 4 else 10 ** 6
GB.RESX = RESX
PI = math.pi; FPS = 24
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
ME = dict(shirt='#FF4D6D', pants='#2B2B33')
FRIEND = dict(shirt='#3BCEAC', pants='#2B2B33', glasses=True)

def mix(a, b, u):
    ca, cb = lin(a), lin(b); return tuple(x + (y - x) * u for x, y in zip(ca, cb))
def setrgb(m, rgb): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
def setemit(m, v): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v
def emat(h, key, rough=0.4): return mat(h, rough, emit=0.001, key=key)

def colstudio(col, floor):
    look(None, col, col, sun=3.0, strength=1.2)
    fm = mat(floor, 0.6, key='sfloor'); wm = mat(col, 0.9, key='swall')
    prim('plane', (0, 0, 0), m=fm, size=400)
    prim('cube', (0, 40, 20), scale=(400, 1, 80), m=wm, size=1)
    plight((-4, -6, 6), 400, '#FFFFFF', 3)
    return fm, wm

def sky_set(top, bottom, strength):
    w = bpy.context.scene.world.node_tree.nodes
    ramp = [n for n in w if n.type == 'VALTORGB'][0]
    ramp.color_ramp.elements[0].color = (*bottom, 1); ramp.color_ramp.elements[1].color = (*top, 1)
    [n for n in w if n.type == 'BACKGROUND'][0].inputs['Strength'].default_value = strength

# ------------------------------------------------------------------ piezas
def cell(parent=None, loc=(0, 0, 0), s=1.0):
    """Celda de silicio: cuadro azul con líneas plateadas."""
    e = empty(loc, parent)
    prim('cube', (0, 0, 0), scale=(s, s, 0.06 * s), m=mat('#1E3A8A', 0.25, key='cell'), parent=e, size=1)
    L = mat('#DDE6EE', 0.3, key='busbar')
    for k in (-0.25, 0.0, 0.25): prim('cube', (k * s, 0, 0.035 * s), scale=(0.02 * s, s * 0.98, 0.01 * s), m=L, parent=e, size=1)
    for k in range(-4, 5): prim('cube', (0, k * 0.11 * s, 0.033 * s), scale=(s * 0.98, 0.006 * s, 0.006 * s), m=L, parent=e, size=1)
    return e

def panel(parent=None, loc=(0, 0, 0), rot=(0, 0, 0), w=1.7, h=1.0, lite=False):
    """Panel solar: placa azul oscura con rejilla de celdas y marco plateado."""
    e = empty(loc, parent); e.rotation_euler = rot
    prim('cube', (0, 0, 0), scale=(w, h, 0.05), m=mat('#1E3A8A', 0.2, key='cell'), parent=e, size=1)
    F = mat('#C9D3DC', 0.35, key='frame')
    for sx in (-1, 1): prim('cube', (sx * w / 2, 0, 0.02), scale=(0.05, h + 0.05, 0.08), m=F, parent=e, size=1)
    for sy in (-1, 1): prim('cube', (0, sy * h / 2, 0.02), scale=(w + 0.05, 0.05, 0.08), m=F, parent=e, size=1)
    if lite: return e
    L = mat('#8FA8D8', 0.3, key='grid')
    for k in range(1, 10): prim('cube', (-w / 2 + k * w / 10, 0, 0.028), scale=(0.012, h, 0.006), m=L, parent=e, size=1)
    for k in range(1, 6): prim('cube', (0, -h / 2 + k * h / 6, 0.028), scale=(w, 0.012, 0.006), m=L, parent=e, size=1)
    return e

def sun_obj(loc, r=1.1):
    s = empty(loc); SUN = mat('#FFD23F', 0.3, emit=2.0, key='sun')
    prim('uv_sphere', (0, 0, 0), m=SUN, parent=s, segments=24, ring_count=14, radius=r, smooth=True)
    for k in range(10):
        a = 2 * PI * k / 10
        prim('cone', (1.6 * r * math.cos(a), 0, 1.6 * r * math.sin(a)), rot=(0, PI / 2 - a, 0), m=SUN, parent=s, vertices=8, radius1=0.22 * r, depth=0.65 * r)
    return s

class Flow:
    """Puntitos de energía amarillos que recorren una línea quebrada. wave>0: corriente alterna (zigzag)."""
    def __init__(s, pts, n=14, r=0.09, col='#FFE14D', wire=True, wcol='#2B2B33'):
        s.p = [V(*p) for p in pts]; s.L = [(b - a).length for a, b in zip(s.p, s.p[1:])]; s.T = sum(s.L)
        M = mat(col, 0.3, emit=3.0, key='dot' + col)
        s.d = [prim('uv_sphere', (0, 0, -50), m=M, segments=10, ring_count=6, radius=r) for _ in range(n)]
        if wire:
            for a, b in zip(s.p, s.p[1:]):
                o = prim('cylinder', (0, 0, 0), m=mat(wcol, 0.5, key='wire' + wcol), vertices=8, radius=r * 0.45, depth=1); GB.set_string(o, a, b)
    def at(s, u):
        d = (u % 1.0) * s.T
        for a, b, l in zip(s.p, s.p[1:], s.L):
            if d <= l: return a + (b - a) * (d / max(l, 1e-6)), (b - a).normalized()
            d -= l
        return s.p[-1], (s.p[-1] - s.p[-2]).normalized()
    def anim(s, t, speed=4.0, on=1.0, wave=0.0, head=None):
        n = len(s.d)
        for j, o in enumerate(s.d):
            u = (t * speed / s.T + j / n)
            if head is not None and (j / n) > head: o.location = (0, 0, -50); continue
            if on <= 0: o.location = (0, 0, -50); continue
            p, dv = s.at(u)
            if wave: p = p + V(0, 0, wave * math.sin(u * s.T * 3.2))
            o.location = p; o.scale = (on,) * 3

class Dollhouse:
    """Casa abierta por delante (corte tipo casa de muñecas) con aparatos que se encienden."""
    def __init__(s, w=9.0, d=6.0, h=3.4):
        s.w, s.d, s.h = w, d, h; s.root = empty()
        WA = mat('#FFB3A7', 0.8, key='dwall'); FL = mat('#E9B872', 0.7, key='dfloor'); OUT_ = mat('#FF8A65', 0.7, key='dout')
        prim('cube', (0, 0, -0.15), scale=(w + 0.6, d + 0.6, 0.3), m=FL, parent=s.root, size=1)
        prim('cube', (0, d / 2, h / 2), scale=(w, 0.25, h), m=WA, parent=s.root, size=1)
        for sx in (-1, 1): prim('cube', (sx * w / 2, 0, h / 2), scale=(0.25, d, h), m=WA, parent=s.root, size=1)
        prim('cube', (0, 0, h + 0.15), scale=(w + 0.6, d + 0.6, 0.3), m=mat('#ECEFF1', 0.7, key='droof'), parent=s.root, size=1)
        prim('cube', (0, -d / 2 - 0.3, 0.6), scale=(w + 0.6, 0.02, 1.2), m=OUT_, parent=s.root, size=1)
        s.panels = [panel(s.root, (-3.0 + 2.0 * i, 0.4, h + 0.8), (-0.45, 0, 0)) for i in range(4)]
        # tablero eléctrico (pared izquierda), lámpara, refri, tele, sofá, aire acondicionado
        prim('cube', (-w / 2 + 0.2, 0.8, 1.7), scale=(0.15, 0.8, 1.1), m=mat('#90A4AE', 0.4, key='breaker'), parent=s.root, size=1)
        s.lamp_m = emat('#FFF59D', 'lampm'); s.tv_m = emat('#4FC3F7', 'tvm'); s.fr_m = emat('#E3F2FD', 'frm'); s.ac_m = emat('#B2EBF2', 'acm')
        prim('cylinder', (-2.4, 1.0, 3.0), m=mat('#18181C', 0.5, key='cord'), parent=s.root, vertices=6, radius=0.02, depth=0.8)
        s.lamp = prim('uv_sphere', (-2.4, 1.0, 2.5), m=s.lamp_m, parent=s.root, segments=16, ring_count=10, radius=0.28, smooth=True)
        prim('cube', (-3.2, 2.3, 1.1), scale=(1.2, 1.0, 2.2), m=mat('#FFFFFF', 0.35, key='fridge'), parent=s.root, size=1)
        s.fr = prim('cube', (-3.2, 1.79, 1.4), scale=(0.9, 0.02, 1.0), m=s.fr_m, parent=s.root, size=1)
        prim('cube', (1.6, d / 2 - 0.35, 1.7), scale=(2.4, 0.15, 1.4), m=mat('#18181C', 0.3, key='tvbody'), parent=s.root, size=1)
        s.tv = prim('cube', (1.6, d / 2 - 0.44, 1.7), scale=(2.2, 0.02, 1.2), m=s.tv_m, parent=s.root, size=1)
        prim('cube', (1.6, -0.6, 0.35), scale=(2.6, 1.0, 0.7), m=mat('#7E57C2', 0.8, key='sofa'), parent=s.root, size=1)
        prim('cube', (1.6, -1.0, 0.8), scale=(2.6, 0.3, 1.2), m=mat('#7E57C2', 0.8, key='sofa'), parent=s.root, size=1)
        prim('cube', (w / 2 - 0.25, 0.8, 2.8), scale=(0.3, 1.6, 0.5), m=mat('#FFFFFF', 0.4, key='acbody'), parent=s.root, size=1)
        s.ac = prim('cube', (w / 2 - 0.42, 0.8, 2.62), scale=(0.02, 1.4, 0.12), m=s.ac_m, parent=s.root, size=1)
        AW = mat('#B2EBF2', 0.3, emit=1.0, key='air')
        s.air = [prim('cylinder', (0, 0, -50), rot=(0, PI / 2, 0), m=AW, vertices=6, radius=0.03, depth=0.8) for _ in range(5)]
        s.plant = prim('uv_sphere', (3.6, 2.2, 0.8), m=mat('#3BCB5A', 0.6, key='plant'), parent=s.root, segments=12, ring_count=8, radius=0.5)
    def power(s, t, lamp, fridge, tv, ac):
        setemit(s.lamp_m, 6 * lamp); setemit(s.fr_m, 2 * fridge); setemit(s.tv_m, 3 * tv); setemit(s.ac_m, 2 * ac)
        for j, a in enumerate(s.air):
            u = (t * 1.2 + j / 5) % 1.0
            a.location = (s.w / 2 - 0.9 - 1.6 * u, 0.4 + 0.2 * j, 2.4 - 0.4 * u) if ac > 0.5 else (0, 0, -50)

def solar_house(x=0, y=0, wall='#FFD23F', roof_panels=8, show=None, lite=False):
    """Casa por fuera con techo plano y paneles inclinados. show(i) -> escala de aparición del panel i."""
    e = empty((x, y, 0))
    prim('cube', (0, 0, 1.8), scale=(8, 6, 3.6), m=mat(wall, 0.7, key='sh' + wall), parent=e, size=1)
    prim('cube', (0, 0, 3.75), scale=(8.4, 6.4, 0.3), m=mat('#ECEFF1', 0.7, key='droof'), parent=e, size=1)
    prim('cube', (0, -3.02, 1.05), scale=(1.0, 0.08, 2.1), m=mat('#8D5524', 0.6, key='hdoor'), parent=e, size=1)
    GL = mat('#FFF59D', 0.2, emit=0.001, key='swin')
    for xx in (-2.4, 2.4): prim('cube', (xx, -3.02, 1.9), scale=(1.4, 0.08, 1.1), m=GL, parent=e, size=1)
    ps = []
    for k in range(roof_panels):
        i, j = k % 4, k // 4
        ps.append(panel(e, (-2.85 + 1.9 * i, -1.3 + 2.0 * j, 4.35), (-0.45, 0, 0), lite=lite))
    return e, ps, GL

def ground(col='#6FD34A'):
    prim('plane', (0, 0, 0), m=mat(col, 0.8, key='grass'), size=600)

# ------------------------------------------------------------------ TOMAS
def C0():
    """Gancho: un rayo de sol cae en el techo, la energía baja por el cable y enciende la tele (casa abierta)."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1); ground(); clouds(random.Random(2), 6, zr=(30, 50))
    hs = Dollhouse(); sun = sun_obj((-8, 14, 16), 1.6)
    ray = prim('cylinder', (0, 0, -50), m=mat('#FFE14D', 0.3, emit=4, key='ray'), vertices=12, radius=0.18, depth=1)
    fl = Flow([(-2.0, 0.4, 4.0), (-4.3, 0.4, 3.6), (-4.3, 0.8, 2.2), (-4.3, 2.2, 1.7), (1.6, 2.6, 1.7)], n=18)
    me = Person(ME); cam, tgt = make_cam(24)
    def anim(t):
        k = sm(t / 0.5); a = V(-8, 14, 16); b = V(-1.0, 0.4, 4.2)
        GB.set_string(ray, a, a + (b - a) * max(k, 0.01)); ray.hide_render = t > 1.8
        fl.anim(t, 6, on=1.0 if t > 0.5 else 0, head=min(1.0, (t - 0.5) / 0.8))
        tv = sm((t - 1.4) / 0.2); hs.power(t, 0, 0, tv, 0)
        me.pose(pos=(1.6, -0.8, 0.45), yaw=PI, crouch=0.6, wide=tv, mouth=0.7 * tv, browup=tv, armL=(-2.6 * tv, -0.4, 0, -0.3), armR=(-2.6 * tv, 0.4, 0, -0.3))
        u = sm(t / 4.6); cam.location = V(1.2, -13, 5.2).lerp(V(0.8, -11, 4.4), u); tgt.location = V(0, 0.5, 2.4)
        sun.rotation_euler = (0, t * 0.5, 0)
    return anim

def C1():
    """En hora y media el sol manda a la Tierra más energía de la que el mundo gasta en un año."""
    look(None, '#0B1033', '#1B2470', sun=2.0, strength=1.0)
    r = random.Random(5); ST = mat('#FFFFFF', 0.3, emit=3, key='star')
    for _ in range(140): prim('uv_sphere', (r.uniform(-60, 60), r.uniform(30, 60), r.uniform(-40, 60)), m=ST, segments=6, ring_count=4, radius=r.uniform(0.06, 0.18))
    sun = sun_obj((-9, 10, 8), 4.0)
    earth = empty((6, 0, 2))
    prim('uv_sphere', (0, 0, 0), m=mat('#2E86FF', 0.5, key='ocean'), parent=earth, segments=32, ring_count=18, radius=2.2, smooth=True)
    for k in range(9):
        a = r.uniform(0, 2 * PI); z = r.uniform(-1.4, 1.4); rr = math.sqrt(max(0.1, 2.2 ** 2 - z * z))
        prim('uv_sphere', (rr * math.cos(a), rr * math.sin(a), z), scale=(0.9, 0.9, 0.5), m=mat('#3BCB5A', 0.6, key='land'), parent=earth, segments=12, ring_count=8, radius=0.6)
    fl = Flow([(-5.5, 8, 6.5), (4.2, 0.6, 2.6)], n=30, r=0.16, wire=False)
    cam, tgt = make_cam(28)
    def anim(t):
        fl.anim(t, 7); earth.rotation_euler = (0.3, 0, t * 0.4); sun.rotation_euler = (0, t * 0.2, 0)
        g = 1 + 0.08 * sm((t - 3) / 1.5) * (1 + 0.3 * math.sin(t * 12)); earth.scale = (g, g, g)
        u = sm(t / 5.6); cam.location = V(0, -26, 5).lerp(V(2, -21, 4), u); tgt.location = V(0, 2, 4)
    return anim

def C2():
    """Primer problema: la luz no es electricidad (el rayo pega en el foco y no pasa nada)."""
    fm, wm = colstudio('#FFD23F', '#F5B800')
    sun = sun_obj((-4.5, 2, 7.0), 1.0)
    ray = prim('cylinder', (0, 0, -50), m=mat('#FFFFFF', 0.3, emit=3, key='ray2'), vertices=10, radius=0.12, depth=1)
    bm = emat('#FFF59D', 'bulb')
    bulb = prim('uv_sphere', (0.8, 0, 2.2), scale=(1, 1, 1.15), m=bm, segments=20, ring_count=12, radius=0.9, smooth=True)
    prim('cylinder', (0.8, 0, 1.15), m=mat('#9E9E9E', 0.3, key='socket'), vertices=16, radius=0.4, depth=0.6)
    me = Person(ME); cam, tgt = make_cam(30)
    def anim(t):
        k = sm((t - 0.3) / 0.6); a = V(-4.5, 2, 7); b = V(0.6, 0, 2.6); GB.set_string(ray, a, a + (b - a) * max(k, 0.01))
        setemit(bm, 0.6 * math.exp(-((t - 1.2) ** 2) * 30))
        w = sm((t - 1.6) / 0.5)
        me.pose(pos=(2.9, -1.0, 0), yaw=0.4, worry=w, mouth=0.3, look=(-0.6, 0.3), armR=(-2.9 * w, 0.4, 0, -1.9 * w), tilt=0.2 * w)
        cam.location = V(0, -11, 3.2); tgt.location = V(0, 0, 2.5); sun.rotation_euler = (0, t, 0)
    return anim

def C3():
    """Solución: una celda de silicio aparece con rebote y gira."""
    fm, wm = colstudio('#4D96FF', '#3A7CE0'); c = cell(None, (0, 0, 2.4), 2.6); cam, tgt = make_cam(32)
    sp = [prim('uv_sphere', (0, 0, -50), m=mat('#FFFFFF', 0.3, emit=2, key='spark'), segments=8, ring_count=6, radius=0.07) for _ in range(16)]
    def anim(t):
        s = eb(t / 0.5) if t > 0 else 0.01; c.scale = (s, s, s); c.rotation_euler = (1.0 - 0.25 * sm(t / 3), 0, 0.3 * math.sin(t * 0.9))
        for j, o in enumerate(sp):
            a = 2 * PI * j / 16; k = t - 0.2
            o.location = (2.6 * k * 3 * math.cos(a), -0.3, 2.4 + 2.6 * k * 3 * math.sin(a)) if 0 < k < 0.5 else (0, 0, -50)
        cam.location = V(0, -9, 3.2); tgt.location = V(0, 0, 2.4)
    return anim

def C4():
    """La luz choca con el silicio, empuja electrones… y electrones en movimiento son electricidad (el foco prende)."""
    fm, wm = colstudio('#B15EFF', '#9446E6')
    c = cell(None, (-0.8, 0, 0.6), 3.0); c.rotation_euler = (0, 0, 0)
    r = random.Random(3); PH = mat('#FFE14D', 0.3, emit=4, key='photon')
    ph = [(prim('uv_sphere', (0, 0, -50), m=PH, segments=10, ring_count=6, radius=0.12), r.uniform(-2, 0.4), r.uniform(-1.2, 1.2), r.uniform(0, 1)) for _ in range(14)]
    EL = mat('#4DEBFF', 0.3, emit=3, key='electron')
    el = [(prim('uv_sphere', (0, 0, -50), m=EL, segments=10, ring_count=6, radius=0.09), r.uniform(-2.2, 0.6), r.uniform(-1.3, 1.3), r.uniform(0, 6)) for _ in range(26)]
    fl = Flow([(0.75, 0, 0.66), (2.4, 0, 0.66), (2.4, 0, 1.6)], n=10, col='#4DEBFF')
    bm = emat('#FFF59D', 'bulb4')
    prim('uv_sphere', (2.4, 0, 2.3), scale=(1, 1, 1.15), m=bm, segments=20, ring_count=12, radius=0.6, smooth=True)
    prim('cylinder', (2.4, 0, 1.6), m=mat('#9E9E9E', 0.3, key='socket'), vertices=16, radius=0.28, depth=0.4)
    cam, tgt = make_cam(30)
    def anim(t):
        for o, x, y, ph0 in ph:
            u = (t * 1.3 + ph0) % 1.0; o.location = (x + 1.5 * (1 - u), y, 0.7 + 5 * (1 - u))
        go = sm((t - 1.0) / 1.0)
        for o, x, y, ph0 in el:
            jit = V(0.05 * math.sin(t * 20 + ph0), 0.05 * math.cos(t * 17 + ph0), 0)
            xx = x + go * ((t * 1.5 + ph0) % 2.8)
            o.location = (V(min(xx, 0.65), y * (1 - 0.6 * go), 0.68) + jit) if xx < 0.65 or go < 0.05 else V(0, 0, -50)
        fl.anim(t, 3, on=go, head=min(1, max(0, (t - 1.6) / 0.8)))
        setemit(bm, 6 * sm((t - 2.6) / 0.3))
        cam.location = V(0.3, -7.5, 4.2); tgt.location = V(0.3, 0, 1.2)
    return anim

def C5():
    """Pero una celda sola da medio voltio: ni para cargar tu celular."""
    fm, wm = colstudio('#3BCEAC', '#2BB394')
    c = cell(None, (-1.4, 0, 0.1), 1.8)
    ph = empty((1.4, 0, 0.9)); ph.rotation_euler = (0.25, 0, 0)
    prim('cube', (0, 0, 0), scale=(1.0, 0.12, 1.9), m=mat('#18181C', 0.3, key='phone'), parent=ph, size=1)
    prim('cube', (0, -0.065, 0), scale=(0.88, 0.01, 1.7), m=mat('#263238', 0.3, key='pscreen'), parent=ph, size=1)
    prim('cube', (0, -0.08, 0.1), scale=(0.44, 0.01, 0.8), m=mat('#FFFFFF', 0.3, emit=0.6, key='batout'), parent=ph, size=1)
    bm = mat('#FF3B3B', 0.3, emit=2, key='batlow'); bar = prim('cube', (0, -0.09, -0.2), scale=(0.34, 0.01, 0.12), m=bm, parent=ph, size=1)
    Flow([(-1.0, 0, 0.16), (0.6, 0, 0.16), (1.2, 0, 0.2)], n=1, wire=True)
    me = Person(ME); cam, tgt = make_cam(30)
    def anim(t):
        bar.hide_render = (int(t * 3) % 2) == 1
        s = sm((t - 0.8) / 0.6)
        me.pose(pos=(2.7, -0.9, 0), yaw=0.3, worry=1, mouth=0.4 * s, armL=(-0.6 * s, -1.2 * s, 0, -1.4 * s), armR=(-0.6 * s, 1.2 * s, 0, -1.4 * s), browup=0.5 * s, tilt=0.15 * s)
        cam.location = V(0.6, -10, 2.6); tgt.location = V(0.6, 0, 1.1)
    return anim

def C6():
    """Entonces juntas unas sesenta celdas… y eso ya es un panel solar (las celdas llegan volando a su lugar)."""
    fm, wm = colstudio('#FF8C42', '#F26B1D')
    cs = []; r = random.Random(7)
    for i in range(10):
        for j in range(6):
            o = cell(None, (0, 0, -50), 0.5); home = V(-2.25 + 0.5 * i, -1.25 + 0.5 * j, 0)
            cs.append((o, home, V(r.uniform(-8, 8), r.uniform(-3, 6), r.uniform(4, 9)), 0.06 * (i * 6 + j) / 6 * 2))
    fr = empty((0, 0, 0)); F = mat('#C9D3DC', 0.35, key='frame')
    for sx in (-1, 1): prim('cube', (sx * 2.55, 0, 0), scale=(0.1, 3.1, 0.12), m=F, parent=fr, size=1)
    for sy in (-1, 1): prim('cube', (0, sy * 1.55, 0), scale=(5.2, 0.1, 0.12), m=F, parent=fr, size=1)
    root = empty((0, 0, 2.2)); root.rotation_euler = (1.05, 0, 0)
    for o, *_ in cs: o.parent = root
    fr.parent = root
    cam, tgt = make_cam(30)
    def anim(t):
        for o, home, start, dl in cs:
            k = eo((t - dl) / 0.45); o.location = start.lerp(home, k) if k > 0 else V(0, 0, -50); o.rotation_euler = (0, 0, 3 * (1 - k))
        s = eb((t - 2.9) / 0.4) if t > 2.9 else 0.001; fr.scale = (s, s, s)
        root.rotation_euler = (1.05, 0, 0.12 * math.sin(t * 0.8))
        cam.location = V(0, -9.5, 3.6); tgt.location = V(0, 0, 2.2)
    return anim

def C7():
    """Y llenas el techo de paneles, mirando al sol (aparecen uno por uno)."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1); ground(); rnd = random.Random(3); clouds(rnd, 6, zr=(30, 50))
    for k in range(8): tree(rnd.choice([-1, 1]) * rnd.uniform(7, 22), rnd.uniform(2, 20), rnd.uniform(0.9, 1.4))
    h, ps, GL = solar_house(); sun_obj((-10, 30, 22), 2.4)
    cam, tgt = make_cam(26)
    def anim(t):
        for i, p in enumerate(ps):
            s = eb((t - 0.15 - i * 0.22) / 0.35) if t > 0.15 + i * 0.22 else 0.001; p.scale = (s, s, s)
        u = sm(t / 3.2); cam.location = V(9, -12, 13).lerp(V(7, -11, 12), u); tgt.location = V(0, 0, 3.5)
    return anim

def setup_dcac():
    fm, wm = colstudio('#FF6FD8', '#F04FC0')
    p = panel(None, (-4.6, 0, 1.4), (1.2, 0, 0.3), 2.0, 1.2)
    hs = empty((4.6, 0.5, 0))
    prim('cube', (0, 0, 0.9), scale=(2.0, 1.8, 1.8), m=mat('#FFD23F', 0.7, key='mini'), parent=hs, size=1)
    prim('cylinder', (0, 0, 2.15), rot=(0, -PI / 2, 0), scale=(0.75, 1.15, 1), m=mat('#FF5252', 0.5, key='miniroof'), parent=hs, vertices=3, radius=1, depth=2.2)
    wm2 = emat('#FFF59D', 'miniwin'); prim('cube', (0, -0.92, 1.0), scale=(0.8, 0.04, 0.7), m=wm2, parent=hs, size=1)
    return p, hs, wm2

def C8():
    """Nuevo problema: los paneles dan corriente continua (línea recta) y tu casa usa alterna: chispas."""
    p, hs, wm2 = setup_dcac()
    fl = Flow([(-3.6, 0, 1.0), (3.6, 0, 1.0)], n=16, r=0.11)
    SP = mat('#FF3B3B', 0.3, emit=3, key='sparkr'); r = random.Random(2)
    sp = [(prim('uv_sphere', (0, 0, -50), m=SP, segments=8, ring_count=6, radius=0.08), V(r.uniform(-1, 0.2), r.uniform(-1, 1), r.uniform(-0.2, 1)).normalized(), r.uniform(0, 1)) for _ in range(18)]
    me = Person(ME); cam, tgt = make_cam(28)
    def anim(t):
        fl.anim(t, 3.5)
        for o, dv, ph in sp:
            u = (t * 2 + ph) % 1.0; o.location = V(3.6, 0, 1.0) + dv * (1.2 * u) if t > 1.2 else V(0, 0, -50)
        setemit(wm2, 3 * (1 if (t < 1.2 or int(t * 8) % 3 == 0) and t < 2.2 else 0))
        w = sm((t - 2.0) / 0.5)
        me.pose(pos=(1.4, -2.4, 0), yaw=0.2, worry=w, mouth=0.6 * w, wide=w, armL=(-2.8 * w, -0.3, 0, -1.6 * w), armR=(-2.8 * w, 0.3, 0, -1.6 * w))
        cam.location = V(0, -10.5, 2.8); tgt.location = V(0, 0, 1.3)
    return anim

def C9():
    """Solución: un inversor (caja con pantalla) convierte la recta en ondas; la casita se enciende."""
    p, hs, wm2 = setup_dcac()
    inv = empty((0, 0, 1.0))
    prim('cube', (0, 0, 0), scale=(1.3, 0.8, 1.7), m=mat('#FFFFFF', 0.4, key='inv'), parent=inv, size=1)
    prim('cube', (0, -0.41, 0.3), scale=(0.9, 0.02, 0.5), m=mat('#3BCB5A', 0.3, emit=1.5, key='invscr'), parent=inv, size=1)
    f1 = Flow([(-3.6, 0, 1.0), (-0.66, 0, 1.0)], n=8, r=0.11)
    f2 = Flow([(0.66, 0, 1.0), (3.6, 0, 1.0)], n=8, r=0.11)
    me = Person(ME); cam, tgt = make_cam(28)
    def anim(t):
        s = eb(t / 0.45) if t > 0 else 0.01; inv.scale = (s, s, s)
        f1.anim(t, 3.5); f2.anim(t, 3.5, on=sm((t - 0.6) / 0.3), wave=0.35)
        setemit(wm2, 4 * sm((t - 1.4) / 0.3))
        k = sm((t - 1.5) / 0.4)
        me.pose(pos=(1.4, -2.4, 0), yaw=0.2, smile=k, squint=0.5 * k, armR=(-2.9 * k, 0.4, 0, -0.2))
        cam.location = V(0, -10.5, 2.8); tgt.location = V(0, 0, 1.3)
    return anim

def C10():
    """Del tablero se reparte: luces, refri, tele, aire acondicionado (se encienden uno por uno)."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1); ground()
    hs = Dollhouse()
    paths = [[(-4.3, 0.8, 1.7), (-4.3, 0.8, 3.2), (-2.4, 1.0, 3.2), (-2.4, 1.0, 2.8)],
             [(-4.3, 0.8, 1.7), (-4.3, 2.3, 1.6), (-3.8, 2.3, 1.6)],
             [(-4.3, 0.8, 1.7), (-4.3, 2.75, 0.4), (1.6, 2.75, 0.4), (1.6, 2.75, 1.0)],
             [(-4.3, 0.8, 1.7), (-4.3, 2.75, 3.25), (4.3, 2.75, 3.25), (4.3, 0.8, 3.05)]]
    fls = [Flow(p, n=10, r=0.07) for p in paths]
    me = Person(ME); cam, tgt = make_cam(24)
    def anim(t):
        on = [sm((t - 0.2 - 0.9 * i) / 0.3) for i in range(4)]
        for f, o in zip(fls, on): f.anim(t, 4, on=1 if o > 0 or True else 0, head=o)
        hs.power(t, *[sm((t - 0.6 - 0.9 * i) / 0.2) for i in range(4)])
        me.pose(pos=(1.6, -0.8, 0.45), yaw=PI, crouch=0.6, smile=1, squint=0.4, armR=(-2.6, 0.3, 0, -0.3))
        u = sm(t / 4.8); cam.location = V(0.3, -12.5, 4.0).lerp(V(0, -10.5, 3.6), u); tgt.location = V(0, 0.8, 1.8)
    return anim

def C11():
    """Al mediodía produces más de lo que gastas: la barra de energía se llena y se desborda."""
    look(None, '#2E9BFF', '#CDEFFF', sun=4.0, strength=1.2); ground()
    h, ps, GL = solar_house(); sun = sun_obj((0, 6, 20), 3.0)
    bar = prim('cube', (5.4, -1.5, 0), m=mat('#FFE14D', 0.3, emit=1.5, key='ebar'), size=1)
    prim('cube', (5.4, -1.5, 2.0), scale=(0.9, 0.9, 4.0), m=mat('#FFFFFF', 0.5, alpha=0.3, key='ebox'), size=1)
    r = random.Random(4); DM = mat('#FFE14D', 0.3, emit=3.0, key='dot#FFE14D')
    spill = [(prim('uv_sphere', (0, 0, -50), m=DM, segments=8, ring_count=6, radius=0.12), r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, 1)) for _ in range(24)]
    cam, tgt = make_cam(24)
    def anim(t):
        f = min(1.0, t / 1.8); bar.location = (5.4, -1.5, 2.0 * f); bar.scale = (0.8, 0.8, max(4.0 * f, 0.01))
        for o, dx, dy, ph in spill:
            u = (t * 1.3 + ph) % 1.0
            o.location = (5.4 + dx * 2.5 * u, -1.5 + dy * 2.5 * u, 4.1 + 2.5 * u - 6 * u * u) if t > 1.8 else (0, 0, -50)
        setemit(GL, 0.3); sun.rotation_euler = (0, t * 0.4, 0); s = 1 + 0.05 * math.sin(t * 6); sun.scale = (s, s, s)
        u = sm(t / 3.6); cam.location = V(5, -18, 5).lerp(V(4, -16, 4.6), u); tgt.location = V(2, 0, 3.5)
    return anim

def grid_pole(x, y):
    e = empty((x, y, 0)); W = mat('#8D6E63', 0.7, key='pole')
    prim('cylinder', (0, 0, 4.5), m=W, parent=e, vertices=10, radius=0.2, depth=9)
    prim('cube', (0, 0, 8.4), scale=(3.0, 0.2, 0.2), m=W, parent=e, size=1)
    return e

def C12():
    """El sobrante se va a la red; un medidor lo cuenta… y tu factura baja."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1); ground()
    h, ps, GL = solar_house(); grid_pole(9, 1); grid_pole(22, 1); grid_pole(35, 1)
    Flow([(9, 1, 8.4), (22, 1, 8.4), (35, 1, 8.4)], n=1, r=0.08)
    fl = Flow([(4.1, 0, 3.0), (9, 1, 8.4), (22, 1, 8.4), (35, 1, 8.4)], n=24, r=0.13)
    met = empty((4.06, -1.6, 1.6)); met.rotation_euler = (0, 0, PI / 2)
    prim('cylinder', (0, 0, 0), rot=(PI / 2, 0, 0), m=mat('#ECEFF1', 0.4, key='meter'), parent=met, vertices=24, radius=0.6, depth=0.3)
    needle = prim('cube', (0, -0.17, 0.2), scale=(0.06, 0.02, 0.45), m=mat('#FF3B3B', 0.4, key='needle'), parent=met, size=1)
    bill = empty((-2.0, -5.0, 0))
    prim('cube', (0, 0, 1.3), scale=(1.6, 0.05, 2.2), m=mat('#FFFFFF', 0.6, key='bill'), parent=bill, size=1)
    for k in range(5): prim('cube', (0, -0.04, 1.9 - 0.3 * k), scale=(1.1 if k else 0.6, 0.02, 0.07), m=mat('#90A4AE', 0.6, key='billine'), parent=bill, size=1)
    arrow = prim('cone', (0, -0.05, 0.55), rot=(PI, 0, 0), m=mat('#3BCB5A', 0.4, key='downarrow'), parent=bill, vertices=3, radius1=0.4, depth=0.5)
    me = Person(ME); cam, tgt = make_cam(24)
    def anim(t):
        fl.anim(t, 6)
        needle.location = (0.2 * math.sin(-t * 4), -0.17, 0.2 * math.cos(-t * 4)); needle.rotation_euler = (0, -t * 4, 0)
        s = eb((t - 2.6) / 0.4) if t > 2.6 else 0.001; bill.scale = (s, s, s); arrow.location.z = 0.55 - 0.1 * math.sin(t * 8)
        k = sm((t - 2.9) / 0.4)
        me.pose(pos=(0.2, -5.3, 0), yaw=0.5, smile=k, squint=0.5 * k, armR=(-2.9 * k, 0.3, 0, -0.2), wide=0.5 * (1 - k))
        u = sm(t / 5.0); cam.location = V(4, -19, 5).lerp(V(7, -18, 6), u); tgt.location = V(5, 0, 3.6)
    return anim

def C13():
    """Último problema: de noche no hay sol (el cielo se oscurece, salen estrellas)."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1); ground('#4FB83A')
    h, ps, GL = solar_house(); sun = sun_obj((-14, 30, 14), 2.4)
    r = random.Random(5); ST = mat('#FFFFFF', 0.3, emit=0.001, key='star2')
    for _ in range(90): prim('uv_sphere', (r.uniform(-60, 60), r.uniform(40, 70), r.uniform(8, 50)), m=ST, segments=6, ring_count=4, radius=r.uniform(0.08, 0.2))
    sunl = bpy.data.objects['sun']; me = Person(ME)
    cam, tgt = make_cam(24)
    def anim(t):
        k = sm((t - 0.3) / 1.6)
        sky_set(mix('#3FB4FF', '#0B1033', k), mix('#CDEFFF', '#2A2F6B', k), 1.1 - 0.7 * k)
        sunl.data.energy = 3.4 * (1 - k) + 0.25 * k; sun.location = (-14, 30, 14 - 20 * k); setemit(ST, 3 * k)
        me.pose(pos=(1.5, -5.5, 0), yaw=0.2, worry=k, look=(-0.4, 0.6), mouth=0.3 * k, armR=(-2.9 * k, 0.3, 0, -1.9 * k))
        cam.location = V(4, -18, 4.2); tgt.location = V(1, 0, 3.2)
    return anim

def C14():
    """Solución: batería que guardó energía de día; si no, usas la red."""
    look(None, '#0B1033', '#2A2F6B', sun=0.25, strength=0.45); ground('#2E6B24')
    h, ps, GL = solar_house(); grid_pole(9, 1); grid_pole(22, 1)
    r = random.Random(5); ST = mat('#FFFFFF', 0.3, emit=3, key='star3')
    for _ in range(90): prim('uv_sphere', (r.uniform(-60, 60), r.uniform(40, 70), r.uniform(8, 50)), m=ST, segments=6, ring_count=4, radius=r.uniform(0.08, 0.2))
    moon = prim('uv_sphere', (-12, 40, 26), m=mat('#FFF8E1', 0.5, emit=2, key='moon'), segments=24, ring_count=14, radius=2.5)
    bat = empty((-4.6, -1.0, 0))
    prim('cube', (0, 0, 1.0), scale=(1.0, 1.2, 2.0), m=mat('#ECEFF1', 0.4, key='bat'), parent=bat, size=1)
    bms = [emat('#3BCB5A', 'batbar%d' % k) for k in range(4)]
    for k in range(4): prim('cube', (0.0, -0.62, 0.45 + 0.4 * k), scale=(0.6, 0.02, 0.28), m=bms[k], parent=bat, size=1)
    fb = Flow([(-4.6, -0.4, 2.0), (-4.0, -0.4, 2.0)], n=4, r=0.1)
    fg = Flow([(9, 1, 8.4), (4.1, 0, 3.0)], n=12, r=0.12)
    lamp = plight((0, -1.5, 2.0), 0, '#FFD180', 2)
    cam, tgt = make_cam(24)
    def anim(t):
        s = eb(t / 0.45) if t > 0 else 0.01; bat.scale = (s, s, s)
        for k, m in enumerate(bms): setemit(m, 2.0 if t > 0.4 + 0.15 * k and (t < 3.0 or k < 4 - int((t - 3.0) * 2.5)) else 0.0)
        fb.anim(t, 2, on=1 if t > 0.8 else 0); fg.anim(t, 6, on=sm((t - 3.2) / 0.3))
        w = sm((t - 0.9) / 0.4); setemit(GL, 3 * w); lamp.data.energy = 300 * w
        u = sm(t / 5.4); cam.location = V(-3, -18, 4.5).lerp(V(2, -19, 5.5), u); tgt.location = V(0.5, 0, 3.0)
    return anim

def C15():
    """Sin ruido, sin piezas que se muevan… y dura unos 25 años (barrio con techos solares, vista aérea)."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1); ground(); rnd = random.Random(8); clouds(rnd, 8, zr=(40, 60))
    cols = ['#FFD23F', '#FF6FD8', '#3BCEAC', '#B15EFF', '#FF8C42', '#4D96FF']
    for i in range(-1, 2):
        for j in range(0, 3):
            solar_house(i * 13, j * 13, rnd.choice(cols), lite=True)
    for k in range(20): tree(rnd.uniform(-35, 35), rnd.uniform(-6, 50), rnd.uniform(0.9, 1.5))
    prim('cube', (0, -7, 0.02), scale=(200, 5, 0.04), m=mat('#55565E', 0.8, key='road'), size=1)
    cam, tgt = make_cam(26)
    def anim(t):
        a = -1.75 + 0.1 * t
        cam.location = V(45 * math.cos(a), 15 + 45 * math.sin(a), 24); tgt.location = V(0, 18, 0)
    return anim

def C16():
    """Llamado a enviar: el amigo que deja todas las luces prendidas (todo encendido, bailando)."""
    look(None, '#0B1033', '#2A2F6B', sun=0.6, strength=0.6); ground('#2E6B24')
    hs = Dollhouse(); fr = Person(FRIEND)
    cols = ['#FF4D6D', '#FFD23F', '#3BCEAC', '#4D96FF', '#B15EFF']
    disco = [plight((-3 + 1.5 * i, 0, 3.0), 150, c, 0.5) for i, c in enumerate(cols)]
    cam, tgt = make_cam(24)
    def anim(t):
        hs.power(t, 1, 1, 1, 1)
        for i, l in enumerate(disco): l.data.energy = 150 * (0.5 + 0.5 * math.sin(t * 8 + i * 1.3))
        b = math.sin(t * 9)
        fr.pose(pos=(0.0, -0.5, 0), yaw=0.1 * b, smile=1, squint=0.6, lean=0.1 * b, twist=0.3 * b, walk=t * 9, amp=0.5,
                armL=(-2.8, -0.5 - 0.3 * b, 0, -0.4), armR=(-2.8, 0.5 - 0.3 * b, 0, -0.4))
        u = sm(t / 4.0); cam.location = V(0.4, -12.5, 3.8).lerp(V(0.2, -10.5, 3.4), u); tgt.location = V(0, 0.8, 1.8)
    return anim

# ------------------------------------------------------------------ render
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib3d.MATS.clear(); lib3d.OUTLINE = None
    random.seed(1)
    anim = globals()[SHOT]()
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    n = int(round(SHOTS[SHOT] * FPS))
    for f in range(FSTART, min(FEND, n)):
        anim(f / FPS)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, 'f%04d.jpg' % f)
        bpy.ops.render.render(write_still=True)
