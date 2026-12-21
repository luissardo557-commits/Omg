# "La casa que voló con globos": escenas 3D en estilo caricatura saturado (tipo videojuego, como el video de referencia 1).
# Uso: blender -b -P globos.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sahara'))
import bpy, bmesh, math, random
from mathutils import Vector
import lib3d
from lib3d import *
from people import Person

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT = argv[0]; OUT = argv[1]
RESX = int(argv[2]) if len(argv) > 2 else 540
FSTART = int(argv[3]) if len(argv) > 3 else 0
FEND = int(argv[4]) if len(argv) > 4 else 10 ** 6
PI = math.pi; FPS = 24
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
BCOL = ['#FF4D6D', '#FFD23F', '#3BCEAC', '#4D96FF', '#B15EFF', '#FF8C42', '#FF6FD8']
GUY = dict(shirt='#FF4D6D', pants='#2B2B33')
GUY2 = dict(shirt='#4D96FF', pants='#2B2B33', glasses=True)
GIRL = dict(shirt='#B15EFF', pants='#2B2B33', hat='bun')
WORK = dict(shirt='#FF8C42', pants='#2F4A7A', hat='hard', collar='#FFD23F')

def plight(loc, power=100, hexc='#FFFFFF', radius=0.5):
    d = bpy.data.lights.new('p', 'POINT'); d.energy = power; d.color = lin(hexc); d.shadow_soft_size = radius
    o = link(bpy.data.objects.new('p', d)); o.location = loc; return o

def look(sc, top, bottom, sun=3.2, strength=1.0, sun_rot=(50, 0, 35)):
    setup(world=top, strength=strength, sun_rot=sun_rot, sun_power=sun, resx=RESX)
    ramp = [n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'VALTORGB'][0]
    ramp.color_ramp.elements[0].color = (*lin(bottom), 1); ramp.color_ramp.elements[1].color = (*lin(top), 1)
    e = bpy.context.scene.eevee; e.taa_render_samples = 10; e.use_soft_shadows = True; e.shadow_cascade_size = '1024'
    e.use_bloom = True; e.bloom_intensity = 0.03

def studio(col, floor):
    """Fondo de color liso saturado (como un set de caricatura)."""
    look(None, col, col, sun=3.0, strength=1.2)
    prim('plane', (0, 0, 0), m=mat(floor, 0.6, key='floor' + floor), size=400)
    prim('cube', (0, 40, 20), scale=(400, 1, 80), m=mat(col, 0.9, key='wall' + col), size=1)
    plight((-4, -6, 6), 400, '#FFFFFF', 3)

# ------------------------------------------------------------------ piezas
def set_string(o, a, b):
    d = b - a; L = max(d.length, 0.001)
    o.location = (a + b) / 2; o.scale = (1, 1, L); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

def string_obj(r=0.012):
    return prim('cylinder', (0, 0, -100), m=mat('#F4F4F4', 0.6, key='string'), vertices=5, radius=r, depth=1)

class Balloon:
    def __init__(s, col, size=1.0, string=True, glossy=0.22):
        s.root = empty((0, 0, -100)); s.size = size
        m = mat(col, glossy, key='bal' + col)
        s.body = prim('uv_sphere', (0, 0, 1.15 * size), scale=(size, size, 1.15 * size), m=m, parent=s.root, smooth=True, segments=20, ring_count=12, radius=1)
        s.knot = prim('cone', (0, 0, 0.02 * size), m=m, parent=s.root, vertices=8, radius1=0.12 * size, depth=0.18 * size)
        s.str = string_obj(0.01 + 0.006 * size) if string else None
    def set(s, pos, anchor=None, scale=1.0, wob=0.0, t=0.0):
        s.root.location = pos; s.root.scale = (scale,) * 3
        s.root.rotation_euler = (0.08 * wob * math.sin(t * 2.1 + pos[0]), 0.08 * wob * math.cos(t * 1.7 + pos[1]), 0)
        if s.str is not None:
            if anchor is None: s.str.location.z = -100
            else: set_string(s.str, V(*pos), V(*anchor))
    def pop(s):
        s.root.location.z = -100
        if s.str: s.str.location.z = -100

def cluster(n, R, H, size, seed=1, few_strings=None):
    r = random.Random(seed); out = []
    for i in range(n):
        while True:
            p = V(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))
            if p.length <= 1: break
        off = V(p.x * R, p.y * R, H + p.z * R * 0.8)
        b = Balloon(r.choice(BCOL), size * r.uniform(0.85, 1.15), string=(few_strings is None or i % few_strings == 0))
        out.append((b, off))
    return out

def place_cluster(cl, base, anchor, rise=1.0, t=0.0, wob=1.0):
    for b, off in cl:
        p = base + V(off.x, off.y, off.z * rise)
        b.set(p, anchor, 1.0, wob, t)

class House:
    def __init__(s, w=4.8, d=4.8, h=3.2, wall='#4FC3F7', roof='#FF5252', two=False):
        s.root = empty(); s.w, s.d, s.h = w, d, h
        hh = h * (2 if two else 1)
        W = mat(wall, 0.55, key='hw' + wall); T = mat('#FFFFFF', 0.5, key='trim'); R = mat(roof, 0.45, key='hr' + roof)
        prim('cube', (0, 0, hh / 2), scale=(w, d, hh), m=W, parent=s.root, size=1)
        prim('cube', (0, 0, 0.1), scale=(w + 0.3, d + 0.3, 0.2), m=T, parent=s.root, size=1)
        sx = h * 0.42; sy = (d / 2 + 0.35) / 0.866
        rf = prim('cylinder', (0, 0, hh + 0.5 * sx), rot=(0, -PI / 2, 0), scale=(sx, sy, 1), m=R, parent=s.root, vertices=3, radius=1, depth=w + 0.5)
        prim('cube', (w * 0.28, d * 0.22, hh + 0.75 * sx), scale=(0.5, 0.5, 1.3), m=mat('#C0392B', 0.6, key='chim'), parent=s.root, size=1)
        prim('cube', (0, -d / 2 - 0.02, 1.05), scale=(1.0, 0.08, 2.1), m=mat('#8D5524', 0.6, key='hdoor'), parent=s.root, size=1)
        prim('uv_sphere', (0.35, -d / 2 - 0.08, 1.05), m=mat('#FFD23F', 0.2, key='knob'), parent=s.root, segments=8, ring_count=6, radius=0.07)
        GL = mat('#FFF59D', 0.2, emit=0.4, key='hwin')
        for z in ([hh * 0.55] if not two else [h * 0.55, h * 1.55]):
            for x in (-w * 0.3, w * 0.3):
                prim('cube', (x, -d / 2 - 0.02, z), scale=(0.95, 0.08, 0.95), m=GL, parent=s.root, size=1)
                prim('cube', (x, -d / 2 - 0.05, z), scale=(1.15, 0.04, 0.12), m=T, parent=s.root, size=1)
        for x in (-w * 0.5 - 0.02, w * 0.5 + 0.02):
            prim('cube', (x, 0, hh * 0.55), scale=(0.08, 0.95, 0.95), m=GL, parent=s.root, size=1)
        s.top = V(0, 0, hh + 1.5 * sx)
    def anchor(s): return s.root.location + s.top

def tree(x, y, s=1.0, col='#3BCB5A'):
    e = empty((x, y, 0))
    prim('cylinder', (0, 0, 0.9 * s), m=mat('#8D5524', 0.7, key='trunk'), parent=e, vertices=8, radius=0.18 * s, depth=1.8 * s)
    prim('uv_sphere', (0, 0, 2.4 * s), m=mat(col, 0.5, key='tr' + col), parent=e, smooth=True, segments=16, ring_count=10, radius=1.2 * s)
    return e

def clouds(rnd, n=10, zr=(30, 60), area=150, y0=60):
    M = mat('#FFFFFF', 0.9, emit=0.3, key='cloud')
    for k in range(n):
        e = empty((rnd.uniform(-area, area), rnd.uniform(y0, y0 + 200), rnd.uniform(*zr)))
        for j in range(4): prim('uv_sphere', (j * 3.2 - 5, rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6)), m=M, parent=e, smooth=True, segments=12, ring_count=8, radius=rnd.uniform(2.2, 3.6))

def suburb(seed=2, houses=True):
    look(None, '#3FB4FF', '#BFEFFF', sun=3.4, strength=1.1)
    rnd = random.Random(seed)
    prim('plane', (0, 0, 0), m=mat('#6FD34A', 0.8, key='grass'), size=600)
    prim('cube', (0, -9, 0.01), scale=(600, 6, 0.02), m=mat('#55565E', 0.8, key='road'), size=1)
    for k in range(-30, 31): prim('cube', (k * 6, -9, 0.025), scale=(2.4, 0.25, 0.02), m=mat('#FFFFFF', 0.5, key='line'), size=1)
    prim('cube', (0, -5.2, 0.05), scale=(600, 1.4, 0.1), m=mat('#D9D9D9', 0.7, key='walk'), size=1)
    if houses:
        cols = [('#FFD23F', '#FF5252'), ('#FF6FD8', '#4D96FF'), ('#3BCEAC', '#FF8C42'), ('#B15EFF', '#FFD23F')]
        for i, x in enumerate((-16, -9, 9, 16, 24, -24)):
            w, r = cols[i % 4]; h = House(4.2, 4.2, 3.0, w, r); h.root.location = (x, 2, 0)
        for x in range(-30, 31, 3):
            if abs(x) > 4: prim('cube', (x, -3.6, 0.45), scale=(0.18, 0.12, 0.9), m=mat('#FFFFFF', 0.6, key='fence'), size=1)
        prim('cube', (0, -3.6, 0.7), scale=(60, 0.08, 0.1), m=mat('#FFFFFF', 0.6, key='fence'), size=1)
    for k in range(14):
        x = rnd.choice([-1, 1]) * rnd.uniform(5, 40); tree(x, rnd.uniform(6, 30), rnd.uniform(0.9, 1.5), rnd.choice(['#3BCB5A', '#2EAD4B', '#7AD94A']))
    clouds(rnd)
    return rnd

def eb(x):   # rebote elástico (aparecer con "pop")
    x = max(0.0, min(1.0, x))
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2 if x < 1 else 1.0

# ------------------------------------------------------------------ TOMAS
def H1():
    """Gancho: la casa despega del suelo con cientos de globos; vecinos con la boca abierta."""
    rnd = suburb(); h = House(); cl = cluster(150, 7.5, 17, 1.35, seed=3, few_strings=3)
    ppl = [Person(GUY), Person(GIRL), Person(GUY2)]
    cam, tgt = make_cam(22)
    def anim(t):
        z = 0.0 if t < 0.5 else 1.6 * (t - 0.5) ** 1.7
        h.root.location = (0, 0, z); place_cluster(cl, h.root.location, h.anchor(), 1.0, t)
        for i, p in enumerate(ppl):
            k = sm((t - 0.6 - i * 0.15) / 0.3)
            p.pose(pos=(-3.2 + i * 3.2, -8.0 + (i % 2) * 0.6, 0), yaw=PI + 0.25 * (i - 1), wide=k, mouth=0.9 * k, browup=k, armL=(-2.4 * k, -0.4, 0, -0.2), armR=(-2.4 * k, 0.4, 0, -0.2), look=(0, 0.6))
        u = sm(t / 4.0); cam.location = V(3.5, -16.5, 1.2).lerp(V(4.0, -17.5, 1.0), u); tgt.location = V(0, 0, 6 + z * 0.8)
    return anim

def H3():
    """Un globo de fiesta aparece con rebote."""
    studio('#FFD23F', '#F5B800'); b = Balloon('#FF4D6D', 0.55); cam, tgt = make_cam(35)
    def anim(t):
        s = eb(t / 0.45); bob = 0.12 * math.sin(t * 3)
        b.set((0, 0, 1.4 + bob), (0, 0, 0.0), max(0.001, s), 1, t)
        cam.location = V(0, -6.0 + 0.2 * t, 2.0); tgt.location = V(0, 0, 1.9)
    return anim

def H4():
    """Balanza: el aire pesa casi 7 veces más que el helio."""
    studio('#3BCEAC', '#22A88A'); cam, tgt = make_cam(32)
    D = mat('#2B2B33', 0.5, key='bal_dark'); G = mat('#FFD23F', 0.3, key='bal_gold')
    prim('cylinder', (0, 0, 1.5), m=D, vertices=16, radius=0.12, depth=3)
    prim('cylinder', (0, 0, 0.05), m=D, vertices=24, radius=0.9, depth=0.1)
    beam = empty((0, 0, 3.0)); prim('cube', (0, 0, 0), scale=(5.0, 0.18, 0.18), m=G, parent=beam, size=1)
    pans = []
    for sd, col in ((-1, '#4D96FF'), (1, '#FF6FD8')):
        e = empty((0, 0, 0)); prim('cylinder', (0, 0, 0), m=G, parent=e, vertices=24, radius=0.9, depth=0.08)
        prim('cube', (0, 0, 0.55), scale=(1.0, 1.0, 1.0), m=mat(col, 0.1, alpha=0.75, key='box' + col), parent=e, size=1)
        s1 = string_obj(0.015); pans.append((e, sd, s1))
    def anim(t):
        k = eo((t - 0.6) / 0.8); a = -0.28 * k
        beam.rotation_euler = (0, a, 0)
        for e, sd, s1 in pans:
            end = beam.location + V(2.4 * sd * math.cos(a), 0, -2.4 * sd * math.sin(a))
            e.location = end + V(0, 0, -1.6); set_string(s1, end, e.location + V(0, 0, 0.05))
        cam.location = V(0, -9.0, 2.8); tgt.location = V(0, 0, 2.0)
    return anim

def H5():
    """Pelota bajo el agua: sale disparada hacia arriba (flotabilidad)."""
    studio('#4D96FF', '#2F6FD6'); cam, tgt = make_cam(32)
    prim('cube', (0, 0, 1.6), scale=(3.4, 2.0, 3.2), m=mat('#7FD8FF', 0.05, alpha=0.45, key='tank'), size=1)
    prim('cube', (0, 0, 0.05), scale=(3.6, 2.2, 0.1), m=mat('#2B2B33', 0.5, key='tankb'), size=1)
    ball = prim('uv_sphere', (0, 0, 0), m=mat('#FF8C42', 0.3, key='ballo'), smooth=True, segments=20, ring_count=12, radius=0.35)
    hand = Person(GUY); r = random.Random(2)
    drops = [prim('uv_sphere', (0, 0, -50), m=mat('#BFEFFF', 0.1, key='drop'), segments=8, ring_count=6, radius=0.08) for _ in range(16)]
    dv = [(r.uniform(-1.5, 1.5), r.uniform(-0.5, 0.5), r.uniform(2, 4)) for _ in drops]
    def anim(t):
        rel = 0.7
        if t < rel: z = 0.45
        else: k = t - rel; z = 0.45 + 6 * k * k + 2 * k
        ball.location = (0, 0, min(z, 3.2 + 2.0 * max(0, t - 1.5) - 3 * max(0, t - 1.5) ** 2) if z > 3.2 else z)
        hand.pose(pos=(1.8, -1.6, 0), yaw=0.6, armL=(-1.3, -0.4, 0, -0.4), smile=sm((t - 1.3) / 0.2), wide=sm((t - 1.3) / 0.2))
        for d, (vx, vy, vz) in zip(drops, dv):
            k = t - 1.25; d.location = V(vx * k, vy * k, 3.2 + vz * k - 9 * k * k) if k > 0 else V(0, 0, -50)
        cam.location = V(0.8, -7.0, 2.2); tgt.location = V(0, 0, 1.9)
    return anim

def H6():
    """Un globo levanta… una galleta."""
    studio('#FF6FD8', '#E04EBA'); cam, tgt = make_cam(35); b = Balloon('#FFD23F', 0.55)
    ck = empty(); prim('cylinder', (0, 0, 0), rot=(PI / 2, 0, 0), m=mat('#D9A15B', 0.8, key='cookie'), parent=ck, vertices=24, radius=0.32, depth=0.07)
    for k in range(6): prim('uv_sphere', (math.cos(k * 1.1) * 0.18, -0.04, math.sin(k * 1.7) * 0.18), m=mat('#3A2212', 0.6, key='chip'), parent=ck, segments=8, ring_count=6, radius=0.04)
    def anim(t):
        z = 0.35 + 0.35 * sm((t - 0.4) / 2.0)
        ck.location = (0, 0, z); ck.rotation_euler = (0, 0, 0.3 * math.sin(t * 2))
        top = V(0, 0, z + 1.4); b.set(top, (0, 0, z + 0.3), 1, 1, t)
        cam.location = V(0, -5.0, 1.4); tgt.location = V(0, 0, 1.2 + z * 0.5)
    return anim

def H7():
    """Para levantarte a ti: casi 6.000 globos (racimo que crece y te despega)."""
    studio('#7AD94A', '#55B830'); cam, tgt = make_cam(28)
    p = Person(GUY); cl = cluster(220, 3.2, 5.5, 0.38, seed=7, few_strings=4)
    def anim(t):
        n = int(len(cl) * eo(t / 1.8)); lift = max(0.0, t - 1.9) ** 2 * 0.6
        p.pose(pos=(0, 0, lift), yaw=0, armR=(-2.9, 0.15, 0, 0), wide=sm((t - 1.9) / 0.2), mouth=0.6 * sm((t - 1.9) / 0.2), smile=1 - sm((t - 1.9) / 0.2), look=(0, 0.8 if t < 1.9 else -0.6))
        hand = p.hand_pos('R')
        for i, (b, off) in enumerate(cl):
            if i < n: b.set(hand + V(off.x, off.y, off.z), hand, 1, 1, t)
            else: b.pop()
        cam.location = V(0, -11.5, 3.6); tgt.location = V(0, 0, 3.6 + lift * 0.5)
    return anim

def H8():
    """La casa sobre una báscula gigante: la aguja da vueltas y la báscula revienta."""
    studio('#FF8C42', '#E06A1F'); cam, tgt = make_cam(28)
    base = prim('cube', (0, 0, 0.4), scale=(7, 7, 0.8), m=mat('#ECECEC', 0.4, key='scale'), size=1)
    top = prim('cube', (0, 0, 0.9), scale=(6.6, 6.6, 0.2), m=mat('#BDBDBD', 0.4, key='scalet'), size=1)
    dial = prim('cylinder', (0, -3.55, 0.45), rot=(PI / 2, 0, 0), m=mat('#FFFFFF', 0.3, key='dial'), vertices=32, radius=0.6, depth=0.05)
    nd = empty((0, -3.6, 0.45)); prim('cube', (0, 0, 0.25), scale=(0.05, 0.02, 0.5), m=mat('#FF2D2D', 0.3, key='needle'), parent=nd, size=1)
    h = House()
    spr = prim('torus', (0, 0, -50), m=mat('#B0B7C0', 0.2, key='spring'), major_radius=0.25, minor_radius=0.05)
    def anim(t):
        drop = eo(t / 0.4); h.root.location = (0, 0, 1.0 + 6 * (1 - drop))
        crush = sm((t - 1.2) / 0.15); top.location.z = 0.9 - 0.5 * crush; h.root.location.z -= 0.5 * crush
        nd.rotation_euler = (0, -min(t, 1.2) * 14, 0)
        k = t - 1.25; spr.location = V(2.0 + 3 * k, -3.5 - 2 * k, 0.6 + 6 * k - 9 * k * k) if k > 0 else V(0, 0, -50); spr.rotation_euler = (k * 9, k * 5, 0)
        cam.location = V(5.5, -14, 5.0) + shake(t, 1.2, 0.4, 0.25); tgt.location = V(0, 0, 2.6)
    return anim

def H9():
    """Necesitas globos más grandes… MUCHO más grandes."""
    studio('#B15EFF', '#8E3AE0'); cam, tgt = make_cam(24); p = Person(GUY2); b = Balloon('#FF4D6D', 1.0)
    def anim(t):
        g = 0.4 + 2.6 * eo((t - 0.3) / 1.2) + 1.0 * eo((t - 1.6) / 0.6)
        b.set((2.2, 0.5, 0.0), None, g, 0.3, t); b.root.location = (1.0 + g * 0.9, 1.0, 0.0)
        p.pose(pos=(-1.6, -1.0, 0), yaw=-0.5, lean=-0.25 * sm((t - 1.2) / 0.4), wide=sm((t - 0.6) / 0.3), mouth=0.7, browup=1, look=(0.6, 0.7))
        cam.location = V(-0.5, -12.5, 3.0); tgt.location = V(0.8, 0, 3.4)
    return anim

def H10():
    """Globo meteorológico: 2,5 m, más alto que tu puerta."""
    suburb(houses=False); h = House(); cam, tgt = make_cam(28); p = Person(GUY)
    wb = Balloon('#FFFFFF', 1.1, glossy=0.35)
    def anim(t):
        s = eb(t / 0.5); wb.set((-4.4, -4.2, 0.05), None, max(0.001, s), 0.4, t)
        p.pose(pos=(-2.0, -4.0, 0), yaw=-0.9, look=(0.5, 0.8), browup=1, wide=0.5, mouth=0.4)
        cam.location = V(-1.6, -14.5, 2.0); tgt.location = V(-1.8, 0, 1.7)
    return anim

def H11():
    """Una casa normal (de 2 pisos) con cientos de globos… no sube."""
    rnd = suburb(houses=False); h = House(7, 6, 3.0, '#FFD23F', '#4D96FF', two=True)
    cl = cluster(150, 9, 22, 1.35, seed=5, few_strings=3); p = Person(GUY)
    cam, tgt = make_cam(22)
    def anim(t):
        h.root.location = V(0, 0, 0) + shake(t, 0.5, 4, 0.04)
        strain = 0.6 * math.sin(t * 9) * sm(t / 0.6)
        place_cluster(cl, V(0, 0, strain), h.anchor(), 1.0, t, wob=2)
        p.pose(pos=(4.6, -6, 0), yaw=PI + 0.4, worry=1, sweat=1, look=(0, 0.8), armL=(-2.8, -0.3, 0, 0), armR=(-2.8, 0.3, 0, 0), mouth=0.5)
        cam.location = V(10, -24, 3.0); tgt.location = V(0, 0, 10)
    return anim

def H12():
    """Haces trampa: casita súper ligera de casi 5 m por lado (las piezas caen en su lugar)."""
    studio('#4D96FF', '#3A7CE0'); cam, tgt = make_cam(26); h = House()
    parts = sorted(h.root.children, key=lambda o: o.location.z)
    home = [(o, o.location.copy()) for o in parts]
    ws = [Person(WORK), Person(WORK)]
    def anim(t):
        for i, (o, p0) in enumerate(home):
            k = eo((t - 0.2 - i * 0.12) / 0.3); o.location = p0 + V(0, 0, 8 * (1 - k)); o.hide_render = k <= 0
        for i, w in enumerate(ws): w.pose(pos=(-4.2 + 8.4 * i, -3.5, 0), yaw=PI * (0.85 if i else 1.15), smile=1, armR=(-2.5, 0.3, 0, -0.3), squint=0.3)
        u = sm(t / 4.0); cam.location = V(6, -14, 6).lerp(V(8, -12, 5), u); tgt.location = V(0, 0, 2.2)
    return anim

def airfield(rnd=None):
    look(None, '#3FB4FF', '#FFE2B0', sun=3.4, strength=1.1)
    rnd = rnd or random.Random(4)
    prim('plane', (0, 0, 0), m=mat('#E8C27A', 0.9, key='desert'), size=800)
    for k in range(14):
        prim('cone', (rnd.uniform(-300, 300), rnd.uniform(220, 380), 0), m=mat('#C98A4B', 0.9, key='mtn'), vertices=6, radius1=rnd.uniform(40, 80), depth=rnd.uniform(30, 70))
    for k in range(18): prim('cone', (rnd.uniform(-60, 60), rnd.uniform(-40, 60), 0.4), m=mat('#7AA34A', 0.8, key='bush'), vertices=6, radius1=0.6, depth=0.9)
    clouds(rnd, 8, (45, 70))
    return rnd

def H13():
    """300 globos: racimo alto como un edificio de 10 pisos."""
    rnd = airfield(); h = House(); cl = cluster(300, 9, 20, 1.25, seed=9, few_strings=4)
    bld = empty((-26, 8, 0)); prim('cube', (0, 0, 16), scale=(10, 10, 32), m=mat('#9AA0A8', 0.6, key='bld'), parent=bld, size=1)
    for fl in range(10):
        for x in (-3, 0, 3): prim('cube', (x, -5.02, 1.6 + fl * 3.2), scale=(1.8, 0.05, 1.6), m=mat('#BFEFFF', 0.2, key='bwin'), parent=bld, size=1)
    cam, tgt = make_cam(20)
    def anim(t):
        place_cluster(cl, V(0, 0, 0), h.anchor(), 1.0, t)
        u = sm(t / 4.0); cam.location = V(14, -70, 8).lerp(V(10, -64, 9), u); tgt.location = V(-6, 0, 14)
    return anim

def H14():
    """Sueltas las cuerdas: la soga se zafa de la estaca."""
    rnd = airfield(); h = House(); cam, tgt = make_cam(30); p = Person(WORK)
    stake = prim('cylinder', (3.4, -3.2, 0.3), m=mat('#8D5524', 0.7, key='stake'), vertices=8, radius=0.08, depth=0.6)
    rope = prim('cylinder', (0, 0, 0), m=mat('#E8D3A2', 0.8, key='rope'), vertices=8, radius=0.04, depth=1)
    def anim(t):
        rel = t > 0.6
        corner = V(2.4, -2.4, 0.3); end = V(3.4, -3.2, 0.55) if not rel else V(3.4, -3.2, 0.55).lerp(corner + V(0.2, -0.3, 1.5), eo((t - 0.6) / 0.25))
        set_string(rope, corner, end)
        p.pose(pos=(4.2, -3.9, 0), yaw=PI * 1.25, crouch=0.35 * (1 - sm((t - 0.6) / 0.3)), armR=(-1.0, 0.2, 0, -0.4), smile=sm((t - 0.7) / 0.3), wide=sm((t - 0.6) / 0.2))
        cam.location = V(7.2, -4.6, 1.1); tgt.location = V(2.8, -2.9, 0.7)
    return anim

def sky_scene(ground='desert'):
    look(None, '#2E9BFF', '#D6F1FF', sun=3.4, strength=1.1)
    rnd = random.Random(6)
    prim('plane', (0, 0, -3000), m=mat('#E8C27A', 0.9, key='desert'), size=20000)
    clouds(rnd, 30, (-60, 10), area=250, y0=-150)
    return rnd

def H15():
    """Sube a 3.000 m con 2 personas adentro: saludan por la ventana."""
    sky_scene(); h = House(); cl = cluster(300, 9, 20, 1.25, seed=9, few_strings=4)
    a, b = Person(GUY), Person(GIRL); cam, tgt = make_cam(24)
    def anim(t):
        z = t * 0.8; h.root.location = (0, 0, z); place_cluster(cl, h.root.location, h.anchor(), 1.0, t)
        for i, p in enumerate((a, b)):
            wave = math.sin(t * 8 + i)
            p.pose(pos=(-1.44 + 2.88 * i, -2.0, z + 0.25), yaw=0, smile=1, squint=0.4, armR=(-2.8 + 0.3 * wave, 0.3, 0, -0.3))
        an = -1.9 + t * 0.12; cam.location = V(math.cos(an) * 30, math.sin(an) * 30, z + 4); tgt.location = V(0, 0, z + 9)
    return anim

def H16():
    """Flota casi una hora sobre el desierto (vista aérea con la sombra en la arena)."""
    rnd = airfield(); h = House(); cl = cluster(300, 9, 20, 1.25, seed=9, few_strings=4); cam, tgt = make_cam(20)
    def anim(t):
        h.root.location = (t * 1.2, 0, 60); place_cluster(cl, h.root.location, h.anchor(), 1.0, t)
        cam.location = V(30 + t * 1.2, -70, 40); tgt.location = V(t * 1.2, 0, 62)
    return anim

def H17():
    """Allá arriba los globos se inflan más… y más… ¡POP!"""
    look(None, '#2E9BFF', '#D6F1FF', sun=3.4, strength=1.1); cam, tgt = make_cam(30)
    bs = [Balloon(c, 1.0) for c in ('#FF4D6D', '#FFD23F', '#3BCEAC')]
    r = random.Random(3); bits = [prim('cube', (0, 0, -50), scale=(0.25, 0.04, 0.18), m=mat('#FF4D6D', 0.4, key='balbit'), size=1) for _ in range(20)]
    bv = [(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)) for _ in bits]
    def anim(t):
        g = 1 + 0.6 * sm(t / 4.3)
        for i, b in enumerate(bs):
            if i == 0 and t > 4.5: b.pop(); continue
            b.set((-2.6 + 2.6 * i, 0, 0), None, g * (1 + 0.03 * math.sin(t * 6 + i)), 0.5, t)
        k = t - 4.5
        for o, (x, y, z) in zip(bits, bv):
            o.location = V(-2.6 + x * 5 * k, y * 5 * k, 1.6 + z * 5 * k - 3 * k * k) if k > 0 else V(0, 0, -50); o.rotation_euler = (k * 9 * x, k * 7 * y, 0)
        cam.location = V(0, -11, 1.8) + shake(t, 4.5, 0.3, 0.2); tgt.location = V(0, 0, 1.8)
    return anim

def H18():
    """Amigo que se quiere ir lejos de todo: se va volando y te dice adiós."""
    rnd = suburb(); h = House(); cl = cluster(150, 7.5, 17, 1.35, seed=3, few_strings=3)
    fr = Person(dict(shirt='#3BCEAC', pants='#2B2B33', glasses=True)); me = Person(GUY)
    cam, tgt = make_cam(24)
    def anim(t):
        z = 4 + 1.6 * t; h.root.location = (0, 0, z); place_cluster(cl, h.root.location, h.anchor(), 1.0, t)
        fr.pose(pos=(0, -2.7, z + 0.2), yaw=0, smile=1, squint=0.5, armR=(-2.8 + 0.4 * math.sin(t * 9), 0.3, 0, -0.3))
        me.pose(pos=(2.0, -9, 0), yaw=PI * 0.92, worry=0.6, look=(0, 0.8), armL=(-2.6, -0.3, 0, -0.2))
        cam.location = V(4.5, -16, 1.6); tgt.location = V(0.5, 0, 4 + z * 0.6)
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
