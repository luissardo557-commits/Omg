# "La guerra de los emús" (Australia, 1932): escenas 3D en estilo caricatura saturado.
# Reutiliza piezas de globos/globos.py (cielo, estudio de color, árboles, rebote) y las personitas de sahara/people.py.
# Uso: blender -b -P emus.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sahara')); sys.path.insert(0, os.path.join(HERE, '..', 'globos'))
import bpy, math, random
from mathutils import Vector
import lib3d
from lib3d import *
from people import Person
import globos as GB
from globos import look, plight, tree, eb

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT = argv[0]; OUT = argv[1]
RESX = int(argv[2]) if len(argv) > 2 else 540
FSTART = int(argv[3]) if len(argv) > 3 else 0
FEND = int(argv[4]) if len(argv) > 4 else 10 ** 6
GB.RESX = RESX
PI = math.pi; FPS = 24
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
SOLD = dict(shirt='#6B8E23', pants='#4B5320', hat='safari')
OFFICER = dict(shirt='#6B8E23', pants='#4B5320', hat='navy', collar='#FFD23F')
FARMER = dict(shirt='#FF8C42', pants='#2F4A7A', hat='straw')
HUNTER = dict(shirt='#B15EFF', pants='#2B2B33', hat='straw', mustache=True)
FRIEND = dict(shirt='#3BCEAC', pants='#2B2B33', glasses=True)

def mix(a, b, u):
    ca, cb = lin(a), lin(b); return tuple(x + (y - x) * u for x, y in zip(ca, cb))
def setemit(m, v): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = v

# ------------------------------------------------------------------ piezas
class Emu:
    """Emú de caricatura: cuerpo, cuello inclinable, cabeza con ojos y pico, patas que corren. Mira hacia -y con yaw=0."""
    def __init__(s, sc=1.0, body='#8D6E63'):
        s.root = empty(); s.sc = sc
        bm = mat(body, 0.8, key='emubody' + body); NECK = mat('#7FB3E6', 0.7, key='emuneck'); LEG = mat('#6D5D50', 0.7, key='emuleg')
        prim('uv_sphere', (0, 0, 1.05), scale=(0.5, 0.8, 0.55), m=bm, parent=s.root, smooth=True, segments=14, ring_count=8, radius=1)
        s.tail = prim('uv_sphere', (0, 0.8, 1.2), scale=(0.38, 0.45, 0.38), m=bm, parent=s.root, smooth=True, segments=12, ring_count=8, radius=1)
        s.nk = empty((0, -0.55, 1.3), s.root)
        prim('cylinder', (0, 0, 0.5), m=NECK, parent=s.nk, vertices=10, radius=0.1, depth=1.0)
        hd = prim('uv_sphere', (0, 0, 1.05), scale=(0.17, 0.2, 0.16), m=NECK, parent=s.nk, smooth=True, segments=12, ring_count=8, radius=1)
        prim('cone', (0, -0.3, 1.02), rot=(PI / 2, 0, 0), m=mat('#3E2723', 0.5, key='beak'), parent=s.nk, vertices=8, radius1=0.07, depth=0.22)
        EW = mat('#FFFFFF', 0.3, emit=0.2, key='eyew'); PU = mat('#0A0A0A', 0.3, key='pupil')
        for sd in (-1, 1):
            prim('uv_sphere', (0.11 * sd, -0.1, 1.1), m=EW, parent=s.nk, segments=10, ring_count=6, radius=0.07)
            prim('uv_sphere', (0.15 * sd, -0.13, 1.1), m=PU, parent=s.nk, segments=8, ring_count=6, radius=0.035)
        s.hips = []
        for sd in (-1, 1):
            hp = empty((0.22 * sd, 0.1, 0.85), s.root)
            prim('cylinder', (0, 0, -0.38), m=LEG, parent=hp, vertices=8, radius=0.055, depth=0.76)
            prim('cube', (0, -0.1, -0.76), scale=(0.16, 0.34, 0.06), m=LEG, parent=hp, size=1)
            s.hips.append(hp)
        s.root.scale = (sc, sc, sc)
    def pose(s, pos, yaw=0.0, run=0.0, amp=0.0, pitch=0.2, peck=0.0, hop=0.0, vis=True):
        s.root.location = pos; s.root.rotation_euler = (0, 0, yaw)
        for k, hp in enumerate(s.hips): hp.rotation_euler = (amp * math.sin(run + k * PI), 0, 0)
        s.nk.rotation_euler = (pitch + 1.2 * peck + 0.12 * amp * math.sin(run * 2), 0, 0)
        s.root.location.z += s.sc * (0.08 * amp * abs(math.sin(run)) + hop)
        s.tail.location.z = 1.2 + 0.06 * amp * math.sin(run * 2)
        s.root.hide_render = not vis

def soldier(**kw): return Person(dict(SOLD, **kw))

class Gun:
    """Ametralladora de caricatura sobre trípode, apunta hacia -y (rota con yaw/pitch)."""
    def __init__(s, sc=1.0):
        s.root = empty(); s.p = empty((0, 0, 1.0 * sc), s.root)
        M = mat('#37474F', 0.4, key='gun'); T = mat('#546E7A', 0.5, key='tripod')
        for k in range(3):
            a = 2 * PI * k / 3 + 0.5
            o = prim('cylinder', (0.4 * sc * math.cos(a), 0.4 * sc * math.sin(a), 0.5 * sc), m=T, parent=s.root, vertices=6, radius=0.03 * sc, depth=1.0 * sc)
            o.rotation_euler = (-0.4 * math.sin(a), 0.4 * math.cos(a), 0)
        prim('cube', (0, -0.5 * sc, 0), scale=(0.16 * sc, 1.2 * sc, 0.2 * sc), m=M, parent=s.p, size=1)
        prim('cylinder', (0, -1.25 * sc, 0), rot=(PI / 2, 0, 0), m=M, parent=s.p, vertices=8, radius=0.05 * sc, depth=0.7 * sc)
        prim('cylinder', (0.2 * sc, -0.1 * sc, 0.2 * sc), m=mat('#FFD23F', 0.4, key='drum'), parent=s.p, vertices=14, radius=0.17 * sc, depth=0.12 * sc)
        s.fm = mat('#FFF176', 0.3, emit=4.0, key='flash'); setemit(s.fm, 0)
        s.flash = prim('uv_sphere', (0, -1.75 * sc, 0), m=s.fm, parent=s.p, segments=8, ring_count=6, radius=0.2 * sc)
    def aim(s, pos, yaw, pitch=0.0, fire=0.0):
        s.root.location = pos; s.root.rotation_euler = (0, 0, yaw); s.p.rotation_euler = (pitch, 0, 0)
        s.flash.hide_render = fire < 0.5

class Truck:
    """Camión militar de caricatura (mira hacia -y) con ametralladora arriba."""
    def __init__(s):
        s.root = empty(); G = mat('#6B8E23', 0.6, key='truck')
        prim('cube', (0, 0.5, 1.0), scale=(1.9, 2.8, 0.9), m=G, parent=s.root, size=1)
        prim('cube', (0, -1.3, 1.35), scale=(1.8, 1.2, 1.5), m=G, parent=s.root, size=1)
        prim('cube', (0, -1.92, 1.55), scale=(1.5, 0.04, 0.55), m=mat('#B3E5FC', 0.1, emit=0.3, key='glass'), parent=s.root, size=1)
        s.wh = []
        for sy in (-1.2, 1.4):
            for sx in (-1, 1):
                w = prim('cylinder', (sx * 1.0, sy, 0.5), rot=(0, PI / 2, 0), m=mat('#263238', 0.7, key='tire'), parent=s.root, vertices=14, radius=0.55, depth=0.3)
                s.wh.append(w)
        s.gun = Gun(0.7); s.gun.root.parent = s.root; s.gun.root.location = (0, 1.0, 1.45)
        s.dr = soldier();
    def pose(s, pos, yaw=0.0, bump=0.0):
        s.root.location = pos + V(0, 0, bump); s.root.rotation_euler = (0.03 * math.sin(bump * 40), 0.02 * math.sin(bump * 31), yaw)

def outback(seed=3, wheat=True):
    look(None, '#2FA8FF', '#FFE6B8', sun=3.6, strength=1.1)
    rnd = random.Random(seed)
    prim('plane', (0, 0, 0), m=mat('#D98B52', 0.9, key='redearth'), size=700)
    if wheat:
        WM = mat('#F5CB45', 0.8, key='wheat'); WD = mat('#D9A52E', 0.8, key='wheatd')
        prim('cube', (0, 14, 0.04), scale=(70, 28, 0.08), m=WM, size=1)
        for k in range(-30, 31, 3): prim('cube', (k, 14, 0.09), scale=(0.35, 28, 0.04), m=WD, size=1)
    for k in range(10):
        x = rnd.choice([-1, 1]) * rnd.uniform(18, 60); tree(x, rnd.uniform(-5, 60), rnd.uniform(1.2, 2.0), rnd.choice(['#7CB342', '#689F38', '#9CCC65']))
    for k in range(7):
        prim('cone', (rnd.uniform(-300, 300), rnd.uniform(150, 330), 0), m=mat('#C0703F', 0.9, key='mesa'), vertices=6, radius1=rnd.uniform(25, 55), depth=rnd.uniform(10, 25))
    GB.clouds(rnd, 6, zr=(35, 55))
    return rnd

def colstudio(col, floor):
    look(None, col, col, sun=3.0, strength=1.2)
    prim('plane', (0, 0, 0), m=mat(floor, 0.6, key='sfloor' + floor), size=400)
    prim('cube', (0, 40, 20), scale=(400, 1, 80), m=mat(col, 0.9, key='swall' + col), size=1)
    plight((-4, -6, 6), 400, '#FFFFFF', 3)

def puff(n=10, col='#E0C9A6', r=0.22):
    M = mat(col, 0.9, key='puff' + col)
    return [prim('uv_sphere', (0, 0, -50), m=M, segments=8, ring_count=6, radius=r) for _ in range(n)]

def paper(col='#FFFFFF'):
    e = empty((0, 0, -50))
    prim('cube', (0, 0, 0), scale=(0.9, 0.02, 1.2), m=mat('#FFFFFF', 0.6, key='paper'), parent=e, size=1)
    prim('cube', (0, -0.015, 0.4), scale=(0.7, 0.01, 0.2), m=mat('#18181C', 0.6, key='ptitle'), parent=e, size=1)
    for k in range(4): prim('cube', (0, -0.015, 0.1 - 0.16 * k), scale=(0.7, 0.01, 0.06), m=mat('#90A4AE', 0.6, key='pline'), parent=e, size=1)
    prim('cube', (-0.22, -0.016, -0.25), scale=(0.3, 0.01, 0.3), m=mat('#8D6E63', 0.6, key='pimg'), parent=e, size=1)
    return e

def medal(parent, loc):
    return prim('uv_sphere', loc, m=mat('#FFD23F', 0.25, emit=0.5, key='medal'), parent=parent, segments=10, ring_count=6, radius=0.1)

# ------------------------------------------------------------------ TOMAS
def D0():
    """Gancho: los soldados marchan con una ametralladora hacia unos emús, que los miran sin mover un músculo."""
    outback(1, wheat=False)
    sd = [soldier() for _ in range(3)]; g = Gun(1.0); em = [Emu(1.0) for _ in range(5)]
    cam, tgt = make_cam(24)
    def anim(t):
        for i, p in enumerate(sd):
            x = -4.6 + 1.5 * t - i * 1.5
            p.pose(pos=(x, -0.4 * i, 0), yaw=PI / 2, walk=t * 7 + i, amp=1.0, lean=0.1, smile=0, squint=0.5)
        g.aim((-2.4 + 1.5 * t, 0.9, 0.0), PI / 2)
        for i, e in enumerate(em):
            e.pose(pos=(3.6 + 1.3 * (i % 3), -1.6 + 1.0 * i, 0), yaw=-PI / 2 + 0.05 * i, pitch=0.1 + 0.1 * math.sin(t * 2 + i), peck=0.0)
        cam.location = V(0.0, -14.0, 2.2); tgt.location = V(0.3, 0, 1.5)
    return anim

def D1():
    """Veinte mil emús se comen todo el trigo del pueblo (vista alta sobre el campo de trigo con una marea de emús)."""
    outback(2); rnd = random.Random(4)
    N = 44; em = [Emu(1.0) for _ in range(N)]
    info = [(rnd.uniform(-26, 26), rnd.uniform(1, 28), rnd.uniform(0, 6), rnd.choice([0, 1, 1])) for _ in range(N)]
    cam, tgt = make_cam(30)
    def anim(t):
        for e, (x, y, ph, mode) in zip(em, info):
            if mode:
                e.pose(pos=(x, y, 0), yaw=ph, pitch=0.2, peck=0.5 + 0.5 * math.sin(t * 5 + ph))
            else:
                e.pose(pos=(x + 6 * math.sin(t * 0.5 + ph), y - 1.5 * t, 0), yaw=math.pi - 0.3, run=t * 11 + ph, amp=0.8)
        u = sm(t / 6.4); cam.location = V(-3, -14, 12).lerp(V(3, -7, 6.5), u); tgt.location = V(0, 10, 0.8)
    return anim

def D2():
    """Los granjeros (veteranos de guerra, con medalla) le piden ayuda al ejército."""
    outback(5)
    f = Person(FARMER); medal(f.chest, (0.12, -0.16, 0.34)); o = Person(OFFICER)
    em = [Emu(1.0) for _ in range(3)]; cam, tgt = make_cam(30)
    def anim(t):
        k = sm((t - 0.2) / 0.5)
        f.pose(pos=(-1.4, -1.0, 0), yaw=0.6, worry=1, mouth=0.4 + 0.3 * math.sin(t * 9), browup=1, armL=(-2.6 * k, -0.6, 0, -0.5 * k), armR=(-2.6 * k, 0.6, 0, -0.5 * k), sweat=1)
        o.pose(pos=(1.4, -1.2, 0), yaw=-0.5, nod=0.1 * math.sin(t * 5), smile=1, squint=0.4, armR=(-2.8 * sm((t - 1.6) / 0.4), 0.3, 0, -1.7 * sm((t - 1.6) / 0.4)))
        for i, e in enumerate(em): e.pose(pos=(-6 + 5 * i, 6 + 1.5 * i, 0), yaw=0.5 * i, pitch=0.2, peck=0.5 + 0.5 * math.sin(t * 5 + i))
        cam.location = V(0, -7.5, 1.5); tgt.location = V(0, 0, 1.3)
    return anim

def D3():
    """El plan: dos soldados, dos ametralladoras y diez mil balas (y una gran pregunta)."""
    colstudio('#FFD23F', '#F5B800')
    s1, s2 = soldier(), soldier(); g1, g2 = Gun(1.0), Gun(1.0)
    cr = empty((0, 1.0, 0))
    for k in range(10): prim('cube', (-1.2 + 0.6 * (k % 5), 0, 0.2 + 0.4 * (k // 5)), scale=(0.55, 0.4, 0.36), m=mat('#8D6E43', 0.7, key='crate'), parent=cr, size=1)
    c = bpy.data.curves.new('q', 'FONT'); c.body = '?'; c.size = 3.2; c.extrude = 0.12; c.align_x = 'CENTER'
    q = bpy.data.objects.new('q', c); bpy.context.scene.collection.objects.link(q); q.data.materials.append(mat('#B15EFF', 0.3, emit=1.0, key='qmark')); q.rotation_euler = (PI / 2, 0, 0)
    cam, tgt = make_cam(32)
    def anim(t):
        s = eb(t / 0.5) if t > 0 else 0.01
        s1.pose(pos=(-2.7, -1, 0), yaw=0.5, smile=1, squint=0.5, armR=(-2.9, 0.3, 0, -0.3) if t > 1.2 else None)
        s2.pose(pos=(2.7, -1, 0), yaw=-0.5, smile=1, squint=0.5, armL=(-2.9, -0.3, 0, -0.3) if t > 1.2 else None)
        g1.aim((-1.5, -2.4, 0), 0.0); g2.aim((1.5, -2.4, 0), 0.0)
        cr.scale = (s, s, s)
        k = sm((t - 2.4) / 0.4); qs = eb((t - 2.4) / 0.5) if t > 2.4 else 0.001
        q.scale = (qs, qs, qs); q.location = (0, -0.2, 3.4 + 0.15 * math.sin(t * 5)); q.rotation_euler = (PI / 2, 0, 0.12 * math.sin(t * 3))
        cam.location = V(0, -10, 3.0); tgt.location = V(0, 0, 2.0)
    return anim

def D4():
    """Primer día: los emús se dividen en grupitos y es imposible apuntarle a todos."""
    outback(6)
    sd = [soldier() for _ in range(2)]; g = Gun(1.0); N = 20; em = [Emu(1.0) for _ in range(N)]
    rnd = random.Random(2); home = [(rnd.uniform(3, 7), rnd.uniform(-3, 3)) for _ in range(N)]
    dirs = [rnd.choice([(0.8, 1.0), (0.5, -1.0), (1.0, 0.1), (0.2, 1.3)]) for _ in range(N)]
    dirs = [(d[0] * rnd.uniform(0.7, 1.2), d[1] * rnd.uniform(0.7, 1.2)) for d in dirs]
    pf = puff(10, '#E0C9A6', 0.3)
    cam, tgt = make_cam(24)
    def anim(t):
        k = max(0.0, t - 1.0)
        for e, (hx, hy), (dx, dy) in zip(em, home, dirs):
            if k > 0: e.pose(pos=(hx + 4.0 * k * dx, hy + 4.0 * k * dy, 0), yaw=math.atan2(dx, -dy), run=t * 12, amp=0.9, pitch=0.25)
            else: e.pose(pos=(hx, hy, 0), yaw=-PI / 2, pitch=0.2)
        for i, p in enumerate(sd): p.pose(pos=(-1.5 - 1.2 * i, -1.5 + 2.2 * i, 0), yaw=PI / 2, worry=0.4, wide=0.6, mouth=0.4, armR=(-2.8, 0.2, 0, -0.2))
        g.aim((-0.2, 0.2, 0), PI / 2 + 0.35 * math.sin(t * 2), 0.0, fire=(int(t * 14) % 2) if 0.9 < t < 3.8 else 0)
        for j, p in enumerate(pf):
            u = ((t * 1.8 + j / 10) % 1.0); p.location = (4.5 + 1.5 * j - 3 * u, -2 + 0.5 * j, 0.4 + 0.7 * u) if t > 1.0 else (0, 0, -50)
        cam.location = V(1.5, -15, 6.5); tgt.location = V(2.0, 0, 0.8)
    return anim

def D5():
    """Segundo día: ametralladora en un camión. Pero el camión no los alcanza y el camino lo sacude tanto que nadie atina."""
    outback(7, wheat=False)
    tk = Truck(); em = [Emu(1.0), Emu(1.0)]; pf = puff(14, '#E0C9A6', 0.35)
    cam, tgt = make_cam(24)
    def anim(t):
        tx = -4 + 5.2 * t; bump = 0.18 * abs(math.sin(t * 14))
        tk.pose(V(tx, 0, 0), PI / 2, bump); tk.root.rotation_euler = (0.05 * math.sin(t * 14), 0, PI / 2)
        for i, e in enumerate(em): e.pose(pos=(tx + 4.5 + 2.2 * t + 3.0 * i, 4.0 - 1.4 * i, 0), yaw=PI / 2, run=t * 13 + i, amp=0.9, pitch=0.25)
        tk.gun.aim(tk.gun.root.location, 0.35 * math.sin(t * 6), 0, fire=0)
        for j, p in enumerate(pf):
            u = ((t * 1.5 + j / 14) % 1.0); p.location = (tx - 2.5 - 3 * u, 0.5 + 0.7 * math.sin(j), 0.3 + 0.8 * u); p.scale = (1 - u * 0.6,) * 3
        cam.location = V(tx + 2, -13, 3.4); tgt.location = V(tx + 2.5, 1, 1.3)
    return anim

def D6():
    """Los emús aguantan lo que sea; aun heridos siguen corriendo (soldado atónito, emú tan campante)."""
    outback(8, wheat=False)
    s = soldier(); e = Emu(1.3); pf = puff(10, '#E0C9A6', 0.25)
    cam, tgt = make_cam(24)
    def anim(t):
        s.pose(pos=(-1.8, -2.2, 0), yaw=0.5, wide=1, mouth=0.9, browup=1, worry=1, armL=(-0.4, -0.6, 0, -1.0), armR=(-0.4, 0.6, 0, -1.0), nod=-0.1)
        x = -5 + 2.3 * t
        e.pose(pos=(x, 1.2, 0), yaw=PI / 2, run=t * 12, amp=0.9, pitch=0.15)
        for j, p in enumerate(pf):
            u = ((t * 2.2 + j / 10) % 1.0); p.location = (x - 1.3 - 1.5 * u, 1.2, 0.2 + 0.5 * u) if t > 0.2 else (0, 0, -50); p.scale = (1 - u * 0.6,) * 3
        cam.location = V(0.0, -11.0, 2.0); tgt.location = V(0.0, 0, 1.5)
    return anim

def D7():
    """Las armas se atascan (humo, el soldado la sacude) y los emús, ahí, comiéndose el trigo."""
    outback(9)
    s = soldier(); g = Gun(1.2); sm_ = puff(12, '#9E9E9E', 0.25); em = [Emu(1.0) for _ in range(5)]
    cam, tgt = make_cam(24)
    def anim(t):
        g.aim((-1.0, -1.8, 0), PI / 2 * 0 + 0.35, 0.0, fire=(int(t * 14) % 2) if t < 1.0 else 0)
        sh = sm((t - 1.0) / 0.2)
        s.pose(pos=(-2.6, -1.4, 0), yaw=-0.3, worry=sh, wide=sh, mouth=0.7 * sh, sweat=sh, armL=(-1.6, 0.3, 0, -0.6 + 0.5 * math.sin(t * 16) * sh), armR=(-1.6, 0.5, 0, -0.6 - 0.5 * math.sin(t * 16) * sh))
        for j, p in enumerate(sm_):
            u = ((t * 0.9 + j / 12) % 1.0); p.location = (-2.1 + 0.3 * math.sin(j + t * 3), -2.2 + 0.2 * j * 0, 1.2 + 2.0 * u) if t > 1.0 else (0, 0, -50); p.scale = (0.5 + u,) * 3
        for i, e in enumerate(em): e.pose(pos=(-1 + 1.9 * i, 5 + 2.0 * (i % 2), 0), yaw=0.4 * i, pitch=0.2, peck=0.5 + 0.5 * math.sin(t * 5 + i))
        cam.location = V(0.0, -11, 2.6); tgt.location = V(0.0, 1, 1.4)
    return anim

def D8():
    """Los periódicos se burlan; el mayor admite que una división con la resistencia de los emús vencería a cualquiera."""
    colstudio('#4D96FF', '#3A7CE0')
    m = Person(OFFICER); medal(m.chest, (0.12, -0.16, 0.34)); e = Emu(1.2); medal(e.root, (0.0, -0.55, 1.3))
    ps = [paper() for _ in range(7)]
    cam, tgt = make_cam(30)
    def anim(t):
        k = sm((t - 1.6) / 0.5)
        m.pose(pos=(-2.0, -1, 0), yaw=0.4, worry=0.4, mouth=0.5 + 0.3 * math.sin(t * 9), armL=(-2.4 * k, -0.6, 0, -0.5), armR=(-0.6, 0.4, 0, -0.5))
        e.pose(pos=(2.6, 0.5, 0), yaw=-0.5, pitch=-0.15 + 0.1 * math.sin(t * 3), hop=0.05 * abs(math.sin(t * 7)))
        for i, p in enumerate(ps):
            a = t * 1.3 + i * 2 * PI / 7; p.location = (0 + 4.6 * math.cos(a), 1.5 + 1.4 * math.sin(a), 2.6 + 0.4 * math.sin(a * 2 + i))
            p.rotation_euler = (0, 0.3 * math.sin(t * 3 + i), 0.5 * math.sin(a))
        cam.location = V(0, -10.5, 2.8); tgt.location = V(0, 0, 1.8)
    return anim

def D9():
    """El ejército se retira (camión que se va), los emús mirando; y otra vez falla."""
    outback(10, wheat=False)
    tk = Truck(); em = [Emu(1.0) for _ in range(3)]; pf = puff(14, '#E0C9A6', 0.4)
    cam, tgt = make_cam(24)
    def anim(t):
        x = -3.0 + 1.0 * t + 0.9 * t * t
        tk.pose(V(x, 3, 0), PI / 2, 0.05 * abs(math.sin(t * 12))); tk.root.rotation_euler = (0.03 * math.sin(t * 12), 0, PI / 2)
        for i, e in enumerate(em): e.pose(pos=(-3.6 + 3.0 * i, -2.0 - 0.5 * (i % 2), 0), yaw=PI / 2, pitch=0.1 + 0.1 * math.sin(t * 2 + i))
        for j, p in enumerate(pf):
            u = ((t * 1.2 + j / 14) % 1.0); p.location = (x - 2.5 - 3 * u, 3 + 0.5 * math.sin(j), 0.3 + 0.8 * u); p.scale = (0.5 + u,) * 3
        cam.location = V(0.0, -11, 2.4); tgt.location = V(0.0, 1.5, 1.3)
    return anim

def D10():
    """El mayor dijo que cayeron 986 emús… casi diez balas por cada uno (el emú sigue, las balas se apilan)."""
    colstudio('#B15EFF', '#9446E6')
    s = soldier(); g = Gun(1.0); e = Emu(1.2); sh = mat('#FFD23F', 0.25, emit=0.5, key='shell')
    shells = [prim('cylinder', (0, 0, -50), m=sh, vertices=8, radius=0.07, depth=0.34) for _ in range(10)]
    cam, tgt = make_cam(32)
    def anim(t):
        n = min(10, int(t * 1.9))
        g.aim((-1.6, -1.0, 0), 0.0 + 0.9, 0.0, fire=(int(t * 15) % 2) if t < 5.4 else 0)
        s.pose(pos=(-2.8, 0.2, 0), yaw=0.6, squint=0.7, worry=0.3, armR=(-2.7, 0.2, 0, -0.1))
        e.pose(pos=(2.2, 0.4, 0), yaw=-0.7 + 0.1 * math.sin(t * 4), pitch=0.1 + 0.1 * math.sin(t * 3), peck=0.0, hop=0.03 * abs(math.sin(t * 6)))
        for i, o in enumerate(shells): o.location = ((-0.2 + 0.28 * (i % 5)), -3.6, 0.2 + 0.28 * (i // 5)) if i < n else (0, 0, -50)
        for i, o in enumerate(shells): o.rotation_euler = (PI / 2, 0, 0.0)
        cam.location = V(0, -11, 3.0); tgt.location = V(0, 0, 1.3)
    return anim

def D11():
    """¡Ganaron los pájaros! Emús celebrando con un trofeo."""
    colstudio('#3BCEAC', '#2BB394')
    em = [Emu(1.0) for _ in range(5)]
    cup = empty((0, 0.5, 0)); GM = mat('#FFD23F', 0.2, emit=0.5, key='gold')
    prim('cylinder', (0, 0, 0.3), m=GM, parent=cup, vertices=16, radius=0.45, depth=0.6)
    prim('cone', (0, 0, 1.2), rot=(PI, 0, 0), m=GM, parent=cup, vertices=16, radius1=0.7, radius2=0.3, depth=0.9)
    prim('cylinder', (0, 0, 0.7), m=GM, parent=cup, vertices=10, radius=0.1, depth=0.4)
    cam, tgt = make_cam(30)
    def anim(t):
        s = eb(t / 0.4) if t > 0 else 0.01; cup.scale = (s, s, s); cup.location = (0, 0.5, 0.0 + 0.3 * abs(math.sin(t * 6)))
        for i, e in enumerate(em):
            x = -4.0 + 2.0 * i; e.pose(pos=(x, 1.5 + (i % 2) * 0.8, 0), yaw=0.15 * (i - 2), pitch=-0.2, hop=0.5 * abs(math.sin(t * 7 + i)))
        cam.location = V(0, -11, 3.0); tgt.location = V(0, 0.5, 1.8)
    return anim

def D12():
    """Los periódicos del mundo; el gobierno prefirió pagar recompensas a cazadores en vez de mandar soldados."""
    colstudio('#FF8C42', '#F26B1D')
    h = Person(HUNTER); s = soldier(); ps = [paper() for _ in range(6)]
    CM = mat('#FFD23F', 0.2, emit=0.6, key='coin'); coins = [prim('cylinder', (0, 0, -50), rot=(PI / 2, 0, 0), m=CM, vertices=14, radius=0.18, depth=0.05) for _ in range(14)]
    cam, tgt = make_cam(30)
    def anim(t):
        w = sm((t - 3.2) / 0.5)
        s.pose(pos=(-3.4 - 4 * max(0, t - 3.0), -1, 0), yaw=PI / 2 if t > 3.0 else 0.3, walk=t * 7 if t > 3.0 else 0, amp=1.0 if t > 3.0 else 0, worry=0.6, wide=0.3)
        h.pose(pos=(2.4, -1, 0), yaw=-0.3, smile=1, squint=0.6, armL=(-2.9 * w, -0.4, 0, -0.2), armR=(-2.9 * w, 0.4, 0, -0.2), wide=0.4 * (1 - w))
        for i, p in enumerate(ps):
            a = t * 1.1 + i * 2 * PI / 6; p.location = (4.2 * math.cos(a), 2.0 + 1.3 * math.sin(a), 3.4 + 0.3 * math.sin(a * 2)); p.rotation_euler = (0, 0.3 * math.sin(t * 3 + i), 0.5 * math.sin(a))
        for j, c in enumerate(coins):
            u = ((t - 3.4) * 0.9 + j / 14) % 1.0
            c.location = (2.4 + 0.9 * math.sin(j * 2.3), -1.0, 6.5 - 5.2 * u) if t > 3.4 else (0, 0, -50); c.rotation_euler = (PI / 2, 0, t * 6 + j)
        cam.location = V(0, -11, 3.2); tgt.location = V(0, 0, 2.6)
    return anim

def D13():
    """Llamado a enviar: el amigo que jura que él sí le ganaría a un pájaro… y el emú le picotea la cabeza."""
    colstudio('#FF6FD8', '#F04FC0')
    fr = Person(FRIEND); e = Emu(1.5)
    cam, tgt = make_cam(30)
    def anim(t):
        b = math.sin(t * 8); k = sm((t - 1.7) / 0.2)
        fr.pose(pos=(-1.8, -1.0, 0), yaw=0.4, smile=1 - k, squint=0.6, armL=(-1.2, -0.9, 0, -2.0), armR=(-1.2, 0.9, 0, -2.0), lean=0.1 * b * (1 - k), wide=k, mouth=0.8 * k, tilt=0.3 * k * math.sin(t * 30))
        pk = 0.0 if t < 1.5 else sm((t - 1.5) / 0.15) * (1 - sm((t - 1.75) / 0.25))
        e.pose(pos=(2.2, 1.0, 0), yaw=-0.5, pitch=0.0 + 0.9 * pk, peck=0.0)
        cam.location = V(0, -10, 3.0); tgt.location = V(0.2, 0, 2.2)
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
