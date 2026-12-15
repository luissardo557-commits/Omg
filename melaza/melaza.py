# "La ola de melaza de Boston" (1919): escenas 3D en estilo caricatura saturado (como el video de referencia 1).
# Reutiliza piezas de globos/globos.py (cielo, estudio de color, casas, nubes, rebote).
# Uso: blender -b -P melaza.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sahara')); sys.path.insert(0, os.path.join(HERE, '..', 'globos'))
import bpy, math, random
from mathutils import Vector
import lib3d
from lib3d import *
from people import Person
import globos as GB
from globos import look, plight, House, tree, clouds, eb

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT = argv[0]; OUT = argv[1]
RESX = int(argv[2]) if len(argv) > 2 else 540
FSTART = int(argv[3]) if len(argv) > 3 else 0
FEND = int(argv[4]) if len(argv) > 4 else 10 ** 6
GB.RESX = RESX
PI = math.pi; FPS = 24
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
MOL = '#7A320C'
OLD1 = dict(shirt='#4D96FF', pants='#2B2B33', hat='straw')
OLD2 = dict(shirt='#FF4D6D', pants='#2B2B33', hat='bun')
OLD3 = dict(shirt='#3BCEAC', pants='#3A3A44', mustache=True, hat='navy')
WORK = dict(shirt='#FF8C42', pants='#2F4A7A', hat='hard', collar='#FFD23F')
FIRE = dict(shirt='#E53935', pants='#22252E', hat='hard', collar='#FFD23F')

def mol(): return mat(MOL, 0.28, key='mol')
def setcol(m, h):
    c = (*lin(h), 1); m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = c
def mix(a, b, u):
    ca, cb = lin(a), lin(b); return tuple(x + (y - x) * u for x, y in zip(ca, cb))
def setrgb(m, rgb): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)

# ------------------------------------------------------------------ piezas
def building(x, y, w, d, h, col, face):
    """Edificio de ladrillo con ventanas en la cara que mira a la calle (face = -1 mira a -x, +1 a +x)."""
    e = empty((x, y, 0))
    prim('cube', (0, 0, h / 2), scale=(w, d, h), m=mat(col, 0.85, key='bk' + col), parent=e, size=1)
    prim('cube', (0, 0, h + 0.25), scale=(w + 0.5, d + 0.5, 0.5), m=mat('#F2E6D0', 0.7, key='corn'), parent=e, size=1)
    GL = mat('#FFE082', 0.3, emit=0.35, key='bwin'); TR = mat('#F2E6D0', 0.7, key='corn')
    fx = face * (w / 2 + 0.03)
    z = 2.2
    while z < h - 1.2:
        for yy in [d * f for f in (-0.3, 0, 0.3)]:
            prim('cube', (fx, yy, z), scale=(0.08, 1.1, 1.5), m=GL, parent=e, size=1)
            prim('cube', (fx + face * 0.04, yy, z - 0.85), scale=(0.1, 1.4, 0.18), m=TR, parent=e, size=1)
        z += 2.8
    return e

def street(seed=3, el=True, y0=-30, y1=160):
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1)
    rnd = random.Random(seed)
    prim('plane', (0, 60, 0), m=mat('#B5A397', 0.85, key='cobble'), size=600)
    for sx in (-1, 1): prim('cube', (sx * 8.6, 60, 0.1), scale=(2.4, 400, 0.2), m=mat('#C9C9D1', 0.8, key='walk'), size=1)
    cols = ['#D2553A', '#B8432E', '#E07A3F', '#C2185B', '#8E44AD', '#E5A13A']
    for sx in (-1, 1):
        y = y0
        while y < y1:
            d = rnd.uniform(7, 11); h = rnd.uniform(9, 17)
            building(sx * 14.5, y + d / 2, 9, d - 0.4, h, rnd.choice(cols), -sx); y += d
    els = []
    if el:
        G = mat('#2E9E5B', 0.6, key='elgreen')
        for y in range(y0, y1, 9):
            els.append(prim('cube', (7.4, y, 3.3), scale=(0.5, 0.5, 6.6), m=G, size=1))
        els.append(prim('cube', (7.4, (y0 + y1) / 2, 6.9), scale=(4.2, y1 - y0, 0.8), m=G, size=1))
    clouds(rnd, 8, zr=(40, 70))
    return rnd, els

class Wave:
    """Ola de melaza: cuerpo + cresta redonda + burbujas. Su frente está en y local = 0 y avanza hacia -y."""
    def __init__(s, H=8.0, width=30, length=220, seed=1):
        s.root = empty(); M = mol(); s.H = H
        prim('cube', (0, length / 2, H * 0.42), scale=(width, length, H * 0.84), m=M, parent=s.root, size=1)
        prim('cylinder', (0, 0, H * 0.52), rot=(0, PI / 2, 0), m=M, parent=s.root, vertices=32, radius=H * 0.52, depth=width, smooth=True)
        r = random.Random(seed); s.blobs = []
        for k in range(26):
            b = prim('uv_sphere', (r.uniform(-width / 2, width / 2), r.uniform(-H * 0.3, H * 0.4), H * r.uniform(0.75, 1.02)), m=M, parent=s.root,
                     smooth=True, segments=16, ring_count=10, radius=r.uniform(0.7, 1.6) * H / 8)
            s.blobs.append((b, b.location.copy(), r.uniform(0, 6)))
        for k in range(18):
            b = prim('uv_sphere', (r.uniform(-width / 2, width / 2), -H * 0.45 + r.uniform(-0.4, 0.4), r.uniform(0.2, 1.2)), m=M, parent=s.root,
                     smooth=True, segments=12, ring_count=8, radius=r.uniform(0.5, 1.1) * H / 8)
            s.blobs.append((b, b.location.copy(), r.uniform(0, 6)))
    def anim(s, t):
        for b, p0, ph in s.blobs: b.location = p0 + V(0, 0.25 * math.sin(t * 5 + ph), 0.3 * math.sin(t * 4 + ph))

class Tank:
    def __init__(s, R=8.0, H=10.0, col='#AEBBC4', alpha=1.0, rivets=True):
        s.root = empty(); s.R, s.H = R, H
        s.m = mat(col, 0.4, alpha=alpha, key='tank%s%.1f' % (col, alpha))
        s.body = prim('cylinder', (0, 0, H / 2), m=s.m, parent=s.root, vertices=48, radius=R, depth=H, smooth=True)
        s.roof = prim('cone', (0, 0, H + 1.0), m=mat('#8E9BA4', 0.5, key='troof'), parent=s.root, vertices=48, radius1=R + 0.25, depth=2.0, smooth=True)
        s.riv = []
        if rivets:
            RM = mat('#5F6B73', 0.4, key='rivet')
            for z in (1.2, H * 0.5, H - 1.2):
                for k in range(40):
                    a = 2 * PI * k / 40
                    s.riv.append(prim('uv_sphere', (R * math.cos(a), R * math.sin(a), z), m=RM, parent=s.root, segments=8, ring_count=6, radius=0.16))

class Drips:
    """Chorros de melaza que bajan por la pared del tanque (del lado que ve la cámara)."""
    def __init__(s, tank, angles, seed=2):
        s.t = tank; r = random.Random(seed); M = mol(); s.items = []
        for a in angles:
            z0 = r.uniform(tank.H * 0.35, tank.H * 0.85)
            st = prim('cylinder', (0, 0, -50), m=M, vertices=8, radius=0.16, depth=1, smooth=True)
            drops = [prim('uv_sphere', (0, 0, -50), m=M, segments=10, ring_count=8, radius=0.26, smooth=True) for _ in range(3)]
            pud = prim('cylinder', (0, 0, -50), m=M, vertices=24, radius=1, depth=0.06, smooth=True)
            s.items.append((a, z0, st, drops, pud, r.uniform(0, 1)))
    def anim(s, t, grow=1.0):
        R = s.t.R + 0.1; c = s.t.root.location
        for a, z0, st, drops, pud, ph in s.items:
            x, y = c.x + R * math.cos(a), c.y + R * math.sin(a)
            L = z0 * min(1.0, grow)
            st.location = (x, y, z0 - L / 2); st.scale = (1, 1, max(L, 0.01))
            for j, d in enumerate(drops):
                u = (t * 0.6 + ph + j / 3) % 1.0
                d.location = (x * 1.004, y * 1.004 if abs(y) > 0 else y, z0 - u * z0)
            rr = 0.6 + 1.0 * min(1.0, grow) * (1 - math.exp(-t * 0.5))
            pud.location = (c.x + (R + rr * 0.6) * math.cos(a), c.y + (R + rr * 0.6) * math.sin(a), 0.04); pud.scale = (rr, rr, 1)

def harbor(seed=5, water='#1E88E5'):
    """Barrio del puerto: tanque junto al agua, edificios de ladrillo, tren elevado, barcos."""
    look(None, '#3FB4FF', '#CDEFFF', sun=3.4, strength=1.1)
    rnd = random.Random(seed)
    prim('plane', (0, 0, 0), m=mat('#B5A397', 0.85, key='cobble'), size=600)
    wm = mat(water, 0.15, key='water')
    prim('cube', (0, 140, -0.2), scale=(600, 200, 0.4), m=wm, size=1)
    prim('cube', (0, 40, 0.3), scale=(600, 1.2, 0.6), m=mat('#C9C9D1', 0.8, key='walk'), size=1)
    for k in range(5):
        e = empty((rnd.uniform(-70, 70), rnd.uniform(60, 120), 0))
        hc = rnd.choice(['#E53935', '#1A237E', '#FFFFFF', '#FFB300'])
        prim('cube', (0, 0, 0.8), scale=(12, 4, 2.4), m=mat(hc, 0.5, key='hull' + hc), parent=e, size=1)
        prim('cube', (-2, 0, 2.8), scale=(4, 3, 2), m=mat('#FFFFFF', 0.5, key='cabin'), parent=e, size=1)
        prim('cylinder', (-2, 0, 5), m=mat('#FFD23F', 0.4, key='stack'), parent=e, vertices=12, radius=0.6, depth=3)
    cols = ['#D2553A', '#B8432E', '#E07A3F', '#C2185B', '#8E44AD', '#E5A13A']
    for k in range(26):
        x = rnd.uniform(-90, 90); y = rnd.uniform(-60, 30)
        if abs(x) < 16 and y > -6: continue
        w = rnd.uniform(7, 11); building(x, y, w, rnd.uniform(7, 11), rnd.uniform(8, 16), rnd.choice(cols), -1 if x > 0 else 1)
    G = mat('#2E9E5B', 0.6, key='elgreen')
    for x in range(-100, 101, 9): prim('cube', (x, 34, 3.3), scale=(0.5, 0.5, 6.6), m=G, size=1)
    prim('cube', (0, 34, 6.9), scale=(200, 4.2, 0.8), m=G, size=1)
    clouds(rnd, 8, zr=(40, 70))
    return rnd, wm

def colstudio(col, floor):
    """Set de color liso cuyos colores se pueden animar."""
    look(None, col, col, sun=3.0, strength=1.2)
    fm = mat(floor, 0.6, key='sfloor'); wm = mat(col, 0.9, key='swall')
    prim('plane', (0, 0, 0), m=fm, size=400)
    prim('cube', (0, 40, 20), scale=(400, 1, 80), m=wm, size=1)
    plight((-4, -6, 6), 400, '#FFFFFF', 3)
    return fm, wm

# ------------------------------------------------------------------ TOMAS
def B0():
    """Gancho: una ola de melaza más alta que una casa corre por la calle; la gente huye hacia la cámara."""
    rnd, _ = street(); wv = Wave(11.0, 26)
    ppl = [Person(OLD1), Person(OLD2), Person(OLD3)]
    cam, tgt = make_cam(24)
    def anim(t):
        front = 70 - 13 * t; wv.root.location = (0, front, 0); wv.anim(t)
        for i, p in enumerate(ppl):
            y = 22 - i * 3 - 4.2 * t
            p.pose(pos=(-3 + 3 * i, y, 0), yaw=0, walk=t * 13 + i, amp=1.0, lean=0.25, mouth=0.9, wide=1, browup=1, worry=1,
                   armL=(-2.6 + 0.5 * math.sin(t * 13 + i), -0.5, 0, -0.4), armR=(-2.6 - 0.5 * math.sin(t * 13 + i), 0.5, 0, -0.4))
        cam.location = V(0.8, -6, 2.2) + shake(t, 1.5, 4, 0.06 + 0.1 * sm((t - 2) / 3)); tgt.location = V(0, 30, 4.5)
    return anim

def B1():
    """Boston, 1919: vista aérea del barrio del puerto con el tanque."""
    harbor(); tk = Tank(); tk.root.location = (0, 12, 0)
    cam, tgt = make_cam(30)
    def anim(t):
        a = -1.9 + 0.12 * t
        cam.location = V(60 * math.cos(a), 12 + 60 * math.sin(a), 38 - 2 * t); tgt.location = V(0, 18, 2)
    return anim

def B2():
    """Tanque gigante: se llena con 8 millones de litros de melaza (tanque semitransparente)."""
    fm, wm = colstudio('#FF8C42', '#F26B1D')
    tk = Tank(6, 9, '#DDE6EA', alpha=0.35)
    tk.body.material_slots[0].material.blend_method = 'BLEND'
    fill = prim('cylinder', (0, 0, 0), m=mol(), vertices=48, radius=5.85, depth=1, smooth=True)
    p = Person(WORK); cam, tgt = make_cam(28)
    def anim(t):
        h = 0.2 + 8.4 * eo(t / 3.4); fill.location = (0, 0, h / 2); fill.scale = (1, 1, h)
        p.pose(pos=(7.6, -4.5, 0), yaw=PI + 0.6, wide=sm(t / 2), mouth=0.6 * sm(t / 2), look=(0, 0.8), armL=(-2.6, -0.3, 0, -0.2))
        u = sm(t / 4.2); cam.location = V(-4, -24, 6).lerp(V(-2, -20, 5), u); tgt.location = V(0.8, 0, 4.2)
    return anim

def B3():
    """El tanque goteaba por todos lados."""
    harbor(); tk = Tank(); tk.root.location = (0, 12, 0)
    dr = Drips(tk, [-PI / 2 + k * 0.17 for k in range(-5, 6)])
    p = Person(OLD3); cam, tgt = make_cam(24)
    def anim(t):
        dr.anim(t, grow=0.3 + t / 1.6)
        p.pose(pos=(3.5, 0.5, 0), yaw=PI - 0.3, worry=1, look=(0, 0.9), mouth=0.4, armR=(-0.6, 0.3, 0, -1.8))
        u = sm(t / 3.0); cam.location = V(-3, -14, 1.4).lerp(V(-1.5, -11, 1.6), u); tgt.location = V(0, 4, 6)
    return anim

def B4():
    """La empresa no lo arregla: lo pinta de café para esconder las fugas."""
    harbor(); tk = Tank(); tk.root.location = (0, 12, 0)
    dr = Drips(tk, [-PI / 2 + k * 0.17 for k in range(-5, 6)])
    paint = prim('cylinder', (0, 12, 0), m=mat('#6B3414', 0.85, key='paint'), vertices=48, radius=8.12, depth=1, smooth=True)
    w = Person(WORK)
    roller = prim('cylinder', (0, 0, -50), rot=(0, PI / 2, 0), m=mat('#6B3414', 0.85, key='paint'), vertices=12, radius=0.22, depth=1.2)
    cam, tgt = make_cam(26)
    def anim(t):
        dr.anim(t + 3, grow=1)
        h = 10 * sm((t - 0.4) / 3.4); paint.location = (0, 12, h / 2); paint.scale = (1, 1, max(h, 0.001)); paint.hide_render = h < 0.02
        zz = min(h, 8.5) + 0.0
        w.pose(pos=(1.0, 12 - 8.9, max(0, zz - 1.6)), yaw=PI, smile=1, squint=0.6, armR=(-2.9 + 0.4 * math.sin(t * 8), 0.2, 0, -0.2), armL=(-0.3, -0.2, 0, -0.4))
        hp = w.hand_pos('R'); roller.location = hp + V(0, 0.2, 0.2)
        u = sm(t / 4.4); cam.location = V(-6, -12, 3).lerp(V(-10, -22, 6), u); tgt.location = V(0, 10, 4 + 1.5 * u)
    return anim

def B5():
    """Los vecinos llenaban cubetas con la melaza que chorreaba y se la llevaban a casa."""
    harbor(); tk = Tank(); tk.root.location = (0, 12, 0)
    angs = [-PI / 2 - 0.25, -PI / 2, -PI / 2 + 0.25]
    dr = Drips(tk, angs)
    ppl = [Person(OLD1), Person(OLD2), Person(OLD3)]
    BM = mat('#B0BEC5', 0.35, key='bucket')
    bk = [prim('cylinder', (0, 0, -50), m=BM, vertices=16, radius=0.32, depth=0.55) for _ in ppl]
    fl = [prim('cylinder', (0, 0, -50), m=mol(), vertices=16, radius=0.29, depth=0.05) for _ in ppl]
    cam, tgt = make_cam(26)
    def anim(t):
        dr.anim(t + 3, grow=1)
        for i, (p, b, f) in enumerate(zip(ppl, bk, fl)):
            a = angs[i]; x, y = 8.9 * math.cos(a), 12 + 8.9 * math.sin(a)
            if i == 2 and t > 2.2:
                k = t - 2.2; px, py = x + 1.2 * k, y - 2.4 * k
                p.pose(pos=(px, py, 0), yaw=0.4, walk=k * 9, amp=0.8, smile=1, squint=0.5, armR=(-0.4, 0.2, 0, -0.1))
                b.location = p.hand_pos('R') + V(0, 0, -0.35)
            else:
                p.pose(pos=(x, y - 0.9, 0), yaw=PI if i != 1 else PI + 0.3, smile=1, crouch=0.35, armR=(-1.2, 0.3, 0, -0.6), armL=(-1.2, -0.3, 0, -0.6))
                b.location = (x, y - 0.2, 0.28)
            fz = min(1.0, (t + 0.5 * i) / 3.0); f.location = b.location + V(0, 0, -0.25 + 0.5 * fz)
        u = sm(t / 5.0); cam.location = V(-7, -6, 2.0).lerp(V(-5, -9, 2.4), u); tgt.location = V(0, 3, 1.4)
    return anim

def B6():
    """Enero: días de frío helado… y de pronto, calor (el fondo pasa de azul a naranja, sube el termómetro)."""
    fm, wm = colstudio('#4D96FF', '#3A7CE0')
    W = mat('#FFFFFF', 0.4, key='thw'); RD = mat('#FF2D2D', 0.3, emit=0.2, key='thr')
    prim('cylinder', (-1.2, 0, 3.6), m=W, vertices=24, radius=0.5, depth=6.4, smooth=True)
    prim('uv_sphere', (-1.2, 0, 0.85), m=RD, segments=20, ring_count=12, radius=0.85, smooth=True)
    fill = prim('cylinder', (-1.2, -0.3, 0), m=RD, vertices=16, radius=0.28, depth=1)
    for k in range(9): prim('cube', (-0.75, -0.42, 1.8 + 0.6 * k), scale=(0.25, 0.05, 0.06), m=mat('#18181C', 0.5, key='tick'), size=1)
    sun = empty((3.2, 2, 6.5))
    SUN = mat('#FFD23F', 0.3, emit=2.0, key='sun')
    prim('uv_sphere', (0, 0, 0), m=SUN, parent=sun, segments=24, ring_count=14, radius=1.1, smooth=True)
    for k in range(10):
        a = 2 * PI * k / 10
        prim('cone', (1.75 * math.cos(a), 0, 1.75 * math.sin(a)), rot=(0, PI / 2 - a, 0), m=SUN, parent=sun, vertices=8, radius1=0.25, depth=0.7)
    r = random.Random(4); SN = mat('#FFFFFF', 0.5, emit=0.4, key='snow')
    snow = [(prim('uv_sphere', (0, 0, -50), m=SN, segments=8, ring_count=6, radius=0.08), r.uniform(-6, 6), r.uniform(-2, 3), r.uniform(0, 9), r.uniform(0.8, 1.4)) for _ in range(70)]
    piles = [prim('uv_sphere', (x, -1.0, 0), scale=(1.3, 0.9, 0.6), m=SN, segments=16, ring_count=8, radius=1, smooth=True) for x in (-3.6, 2.4, 4.6)]
    p = Person(dict(shirt='#3BCEAC', pants='#2B2B33', hat='navy')); cam, tgt = make_cam(32)
    def anim(t):
        k = sm((t - 1.6) / 0.8)
        setrgb(wm, mix('#4D96FF', '#FF8C42', k)); setrgb(fm, mix('#3A7CE0', '#F26B1D', k))
        h = 0.6 + 5.0 * sm((t - 1.7) / 2.2); fill.location = (-1.2, -0.3, 1.2 + h / 2); fill.scale = (1, 1, h)
        s = eb((t - 1.6) / 0.5) if t > 1.6 else 0.001; sun.scale = (s, s, s); sun.rotation_euler = (0, t * 0.8, 0)
        for o, x, y, ph, sp in snow:
            o.location = (x, y, 8.5 - ((t * sp * 2.2 + ph) % 9)) if t < 1.7 else (0, 0, -50)
        for pl in piles: m_ = 1 - sm((t - 1.9) / 2.0); pl.scale = (1.3 * max(m_, 0.01), 0.9 * max(m_, 0.01), 0.6 * max(m_, 0.01))
        cold = 1 - k
        p.pose(pos=(1.6, -1.6, 0), yaw=0.3, crouch=0.15 * cold, armL=(-0.9 * cold, -0.9 * cold, 0, -1.8 * cold), armR=(-0.9 * cold, 0.9 * cold, 0, -1.8 * cold),
               worry=cold, smile=k, sweat=sm((t - 3) / 1), squint=0.4 * k, look=(0.6 * k, 0.6 * k))
        p.root.location.x += 0.03 * cold * math.sin(t * 40)
        cam.location = V(0.4, -12, 3.6); tgt.location = V(0.4, 0, 3.4)
    return anim

def B7():
    """El tanque se hincha… revienta; los remaches salen disparados como balas hacia la cámara."""
    harbor(); tk = Tank(); tk.root.location = (0, 12, 0)
    TB = 1.4; R, H = tk.R, tk.H
    M = tk.m; panels = []
    for k in range(16):
        a = 2 * PI * (k + 0.5) / 16
        o = prim('cube', (0, 0, -50), scale=(2 * PI * R / 16 + 0.05, 0.35, H), m=M, size=1)
        panels.append((o, a, random.Random(k).uniform(0.6, 1.4)))
    r = random.Random(9); RM = mat('#5F6B73', 0.4, key='rivet')
    bullets = [(prim('uv_sphere', (0, 0, -50), m=RM, segments=8, ring_count=6, radius=0.22), V(r.uniform(-0.35, 0.35), -1, r.uniform(-0.25, 0.2)).normalized(), r.uniform(0, 0.6), r.uniform(1.5, 8.5)) for _ in range(40)]
    flood = prim('cylinder', (0, 12, -50), m=mol(), vertices=48, radius=1, depth=1, smooth=True)
    cam, tgt = make_cam(26)
    def anim(t):
        if t < TB:
            g = 1 + 0.06 * sm(t / TB) * (1 + 0.5 * math.sin(t * 30))
            tk.body.scale = (g, g, 1); tk.root.location = V(0, 12, 0) + shake(t, 0.3, 1.2, 0.08)
            for o, a, sp in panels: o.location = (0, 0, -50)
            flood.location = (0, 12, -50)
            for b, *_ in bullets: b.location = (0, 0, -50)
        else:
            k = t - TB
            tk.body.hide_render = True; tk.roof.location = (0, 0, H + 1 + 14 * k - 5 * k * k); tk.roof.rotation_euler = (0.8 * k, 0.5 * k, 0)
            for rv in tk.riv: rv.hide_render = True
            for o, a, sp in panels:
                d = 9 * k * sp
                o.location = (math.cos(a) * (R + d), 12 + math.sin(a) * (R + d), H / 2 + 6 * k * sp - 6 * k * k)
                o.rotation_euler = (0.9 * k * sp * math.sin(a), -0.9 * k * sp * math.cos(a), a + PI / 2)
            for b, dv, dl, z0 in bullets:
                kk = k - dl * 0.3
                b.location = V(r.uniform(-0.01, 0.01), 12 - R, z0) + dv * (40 * kk) if kk > 0 else V(0, 0, -50)
            rr = R + 16 * eo(k / 2.5); hh = max(0.8, H * (1 - eo(k / 1.5)) + 1.5 * math.exp(-k))
            flood.location = (0, 12, hh / 2); flood.scale = (rr, rr, hh)
        cam.location = V(0, -26, 4.5) + shake(t, TB, 2.5, 0.35); tgt.location = V(0, 12, 5)
    return anim

def B8():
    """La ola se lleva todo: carreta, casa y los rieles del tren elevado (vista lateral)."""
    rnd, els = street(seed=7, el=False, y0=-4)
    G = mat('#2E9E5B', 0.6, key='elgreen')
    el = empty((0, 0, 0))
    for x in range(-40, 41, 8): prim('cube', (x, 4, 3.3), scale=(0.5, 0.5, 6.6), m=G, parent=el, size=1)
    deck = prim('cube', (0, 4, 6.9), scale=(90, 3.6, 0.8), m=G, size=1)
    wv = Wave(8.0, 70); wv.root.rotation_euler = (0, 0, -PI / 2)
    cart = empty((6, -2, 0))
    prim('cube', (0, 0, 1.1), scale=(3, 1.6, 0.9), m=mat('#C97A3D', 0.7, key='cart'), parent=cart, size=1)
    for sx in (-1, 1):
        for sy in (-1, 1): prim('cylinder', (sx * 1.0, sy * 0.85, 0.55), rot=(PI / 2, 0, 0), m=mat('#3E2723', 0.6, key='wheel'), parent=cart, vertices=16, radius=0.55, depth=0.12)
    hs = House(4.0, 4.0, 3.0, '#FFD23F', '#4D96FF'); hs.root.location = (-8, 8, 0)
    p = Person(OLD1)
    cam, tgt = make_cam(22)
    def anim(t):
        front = 40 - 9 * t; wv.root.location = (front, 0, 0); wv.anim(t)
        def hit(x0): return max(0.0, x0 - front + 4)
        k = hit(6); cart.location = (6 - 1.0 * k, -2, 1.5 * min(k, 3) * 0.6); cart.rotation_euler = (0.5 * k, 0.3 * k, 0.2 * k)
        k = hit(-8); hs.root.location = (-8 - 1.0 * k, 8, 0.2 * k); hs.root.rotation_euler = (0, -0.12 * k, 0.05 * k)
        k = hit(0); deck.rotation_euler = (0, 0, 0.0); deck.location = (0, 4, 6.9 - 0.4 * k); deck.rotation_euler = (0.25 * min(k, 4) * 0.4, -0.04 * min(k, 6), 0)
        for c in el.children:
            kk = max(0.0, c.location.x - front + 4); c.rotation_euler = (0, -min(1.3, 0.25 * kk), 0)
        px = -2 - 4.5 * t; p.pose(pos=(px, -4, 0), yaw=-PI / 2 * 1.0 + PI, walk=t * 13, amp=1.0, lean=0.3, mouth=0.9, wide=1, worry=1)
        p.root.rotation_euler = (0, 0, PI / 2)
        cam.location = V(-8, -15, 1.4) + shake(t, 1.0, 3, 0.15); tgt.location = V(3, 4, 5.0)
    return anim

def B9():
    """Si la melaza te atrapa, mientras más te mueves… más te hundes."""
    rnd, _ = street(seed=9, el=False)
    prim('cylinder', (0, 10, 0.9), m=mol(), vertices=48, radius=60, depth=0.2)
    p = Person(OLD3); p2 = Person(OLD2)
    cam, tgt = make_cam(32)
    def anim(t):
        z = 1.0 - 0.75 * sm(t / 4.4) - 0.1
        f = math.sin(t * 11)
        p.pose(pos=(0, 0, z - 0.35), yaw=0.15, worry=1, mouth=0.9, wide=1, browup=1, sweat=1, twist=0.25 * f,
               armL=(-2.5 + 0.7 * f, -0.6, 0, -0.5), armR=(-2.5 - 0.7 * f, 0.6, 0, -0.5))
        p2.pose(pos=(-3.4, 6, 0.1 - 0.4 * sm(t / 4)), yaw=0.3, worry=1, mouth=0.7, armL=(-2.9, -0.3, 0, -0.1), armR=(-2.9, 0.3, 0, -0.1))
        cam.location = V(0.6, -5.2, 2.2 - 0.25 * sm(t / 4.4)); tgt.location = V(0, 0, 1.6 - 0.3 * sm(t / 4.4))
    return anim

def B10():
    """El barrio cubierto de melaza; rescatistas. (21 muertos, 150 heridos)"""
    harbor()
    prim('cylinder', (0, 10, 0.5), m=mol(), vertices=64, radius=45, depth=1.0)
    r = random.Random(3); M = mat('#AEBBC4', 0.4, key='tank#AEBBC41.0')
    for k in range(12):
        a = r.uniform(0, 2 * PI); d = r.uniform(10, 30)
        prim('cube', (d * math.cos(a), 10 + d * math.sin(a), 1.2), rot=(r.uniform(-0.6, 0.6), r.uniform(-1.3, 1.3), a), scale=(3.1, 0.35, 8), m=M, size=1)
    ppl = [Person(FIRE) for _ in range(4)]
    cam, tgt = make_cam(28)
    def anim(t):
        for i, p in enumerate(ppl):
            p.pose(pos=(-9 + 5 * i, -8 + 2 * (i % 2), 0.95), yaw=PI + 0.3 * (i - 1.5), worry=1, walk=t * 4 + i, amp=0.3, look=(0, -0.5))
        u = sm(t / 3.4); cam.location = V(-14, -42, 22).lerp(V(-18, -52, 30), u); tgt.location = V(0, 4, 0)
    return anim

def B11():
    """Limpieza: bomberos con mangueras; el agua del puerto se vuelve café."""
    rnd, wm = harbor()
    prim('cylinder', (0, 10, 0.25), m=mol(), vertices=64, radius=30, depth=0.5)
    ppl = [Person(FIRE) for _ in range(3)]
    hoses = [prim('cylinder', (0, 0, -50), m=mat('#FFD23F', 0.5, key='hose'), vertices=8, radius=0.09, depth=1) for _ in ppl]
    WT = mat('#BFE9FF', 0.2, emit=0.4, key='spray')
    drops = [[prim('uv_sphere', (0, 0, -50), m=WT, segments=8, ring_count=6, radius=0.18) for _ in range(14)] for _ in ppl]
    cam, tgt = make_cam(26)
    def anim(t):
        setrgb(wm, mix('#1E88E5', '#6B3414', sm(t / 3.6)))
        for i, (p, hz, dd) in enumerate(zip(ppl, hoses, drops)):
            x = -4 + 4 * i; p.pose(pos=(x, 26, 0), yaw=PI, armR=(-1.6, 0.3, 0, -0.3), armL=(-1.5, -0.3, 0, -0.5), squint=0.5)
            hp = p.hand_pos('R'); GB.set_string(hz, hp, V(x + 1, 22, 0)); hz.scale = (1, 1, hz.scale.z)
            for j, d in enumerate(dd):
                u = ((t * 1.6 + j / 14) % 1.0)
                d.location = hp + V(0.4 * math.sin(i + j), 10 * u, 3.5 * u - 5 * u * u)
        u = sm(t / 4.0); cam.location = V(3, 14, 7.0).lerp(V(1.5, 12.5, 8.0), u); tgt.location = V(0, 50, 0.0)
    return anim

def B12():
    """Durante años, en los días de calor, el barrio olía a dulce (ondas de olor que suben)."""
    rnd, _ = street(seed=11)
    p = Person(OLD2); p2 = Person(OLD1)
    SM = mat('#C98A4B', 0.4, emit=0.6, alpha=0.75, key='smell'); SM.blend_method = 'BLEND'
    chains = [[prim('uv_sphere', (0, 0, -50), m=SM, segments=8, ring_count=6, radius=0.11) for _ in range(16)] for _ in range(7)]
    xs = [-4.5, -2.5, -0.6, 1.4, 3.2, -3.5, 2.2]; ys = [6, 9, 4, 8, 5, 14, 13]
    cam, tgt = make_cam(26)
    def anim(t):
        for c, x0, y0 in zip(chains, xs, ys):
            for j, s in enumerate(c):
                z = (j * 0.32 + t * 0.9) % 5.2
                s.location = (x0 + 0.35 * math.sin(z * 2.2 - t * 3), y0, z + 0.1); sc = 1 - z / 5.4; s.scale = (sc, sc, sc)
        k = sm((t - 0.5) / 0.8)
        p.pose(pos=(-1.2, 1.5, 0), yaw=0.3, nod=-0.35 * k, squint=k, smile=k, mouth=0.2, armL=(-0.8, -0.6, 0, -1.6))
        p2.pose(pos=(1.4, 2.6, 0), yaw=-0.3, nod=-0.3 * k, squint=k, smile=k)
        cam.location = V(0.3, -7, 2.0); tgt.location = V(0, 6, 2.0)
    return anim

def B13():
    """Llamado a enviar: el amigo que le echa demasiado jarabe a los panqueques (el charco crece sin parar)."""
    fm, wm = colstudio('#FF6FD8', '#F04FC0')
    prim('cylinder', (0, 0, 0.08), m=mat('#FFFFFF', 0.3, key='plate'), vertices=40, radius=2.2, depth=0.16, smooth=True)
    PC = mat('#E8A54B', 0.6, key='pancake')
    for k in range(5): prim('cylinder', (0.03 * k, 0, 0.35 + k * 0.34), m=PC, vertices=40, radius=1.6, depth=0.3, smooth=True)
    prim('cube', (0, 0, 2.05), scale=(0.55, 0.55, 0.3), m=mat('#FFE45C', 0.4, key='butter'), size=1)
    top = prim('cylinder', (0, 0, 1.9), m=mol(), vertices=40, radius=1.62, depth=0.08, smooth=True)
    sides = [prim('cylinder', (1.62 * math.cos(a), 1.62 * math.sin(a), 1.0), m=mol(), vertices=8, radius=0.14, depth=1, smooth=True) for a in (-1.9, -1.3, -2.4, -0.7)]
    pud = prim('cylinder', (0, 0, 0.03), m=mol(), vertices=48, radius=1, depth=0.06, smooth=True)
    bot = empty((-0.6, 0.2, 4.6)); bot.rotation_euler = (0, 2.3, 0)
    prim('cylinder', (0, 0, 0), m=mat('#7A3B12', 0.2, key='bottle'), parent=bot, vertices=20, radius=0.45, depth=1.6, smooth=True)
    prim('cylinder', (0, 0, 1.0), m=mat('#FF4D6D', 0.4, key='cap'), parent=bot, vertices=16, radius=0.2, depth=0.5)
    stream = prim('cylinder', (0, 0, -50), m=mol(), vertices=10, radius=0.1, depth=1, smooth=True)
    fr = Person(dict(shirt='#3BCEAC', pants='#2B2B33', glasses=True))
    cam, tgt = make_cam(30)
    def anim(t):
        bpy.context.view_layer.update()
        mouth = bot.matrix_world @ V(0, 0, 1.2); GB.set_string(stream, mouth, V(0, 0, 2.1))
        for i, s in enumerate(sides):
            L = min(1.9, 0.4 + 0.6 * t + 0.2 * i); s.location.z = 1.95 - L / 2; s.scale = (1, 1, L)
        rr = 1.6 + 2.4 * t; pud.scale = (rr, rr, 1)
        fr.pose(pos=(2.6, -0.6, 0), yaw=-0.5, smile=1, squint=0.5, armL=(-2.4, -0.3, 0, -0.3), wide=sm((t - 2.5) / 1))
        u = sm(t / 4.0); cam.location = V(1.5, -10, 3.2).lerp(V(1.0, -8.5, 2.8), u); tgt.location = V(0.6, 0, 1.6)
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
