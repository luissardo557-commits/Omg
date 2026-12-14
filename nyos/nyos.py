# "El lago que mató un pueblo" (Lago Nyos, Camerún, 1986): escenas 3D.
# Uso: blender -b -P nyos.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os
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
SHOTS = {'A1': 4.4, 'A2': 3.3, 'A3': 3.6, 'A4': 2.9, 'A5': 4.1, 'A6': 4.0, 'A7': 2.8, 'A8': 4.1, 'A9': 2.8, 'A10': 4.2,
         'A11': 2.7, 'A12': 2.8, 'A13': 5.0, 'A14': 5.6, 'A15': 4.0}
VILL = [dict(shirt='#E2702A', pants='#3A3A40'), dict(shirt='#2BA39A', pants='#2B2B33'), dict(shirt='#D4A72C', pants='#3A3A40', hat='bun'),
        dict(shirt='#8E44AD', pants='#2B2B33'), dict(shirt='#C0392B', pants='#33333B', hat='straw')]
LAKE_C = V(0, 40, 0); LAKE_R = 14.5

def speed_settings():
    e = bpy.context.scene.eevee; e.taa_render_samples = 8; e.use_soft_shadows = False; e.shadow_cascade_size = '1024'

def plight(loc, power=100, hexc='#FFC27A', radius=0.3):
    d = bpy.data.lights.new('p', 'POINT'); d.energy = power; d.color = lin(hexc); d.shadow_soft_size = radius
    o = link(bpy.data.objects.new('p', d)); o.location = loc; return o

def stars(n=300, R=420):
    S = mat('#FFFFFF', 0.5, emit=6.0, key='star'); rnd = random.Random(4)
    for _ in range(n):
        a = rnd.uniform(0, 2 * PI); e = rnd.uniform(0.1, 1.4)
        prim('ico_sphere', (math.cos(a) * math.cos(e) * R, math.sin(a) * math.cos(e) * R + 100, math.sin(e) * R), m=S, subdivisions=1, radius=rnd.uniform(0.6, 1.3))
    prim('uv_sphere', (-110, 360, 150), m=mat('#F4F1E0', 0.5, emit=3.0, key='moon'), segments=24, ring_count=12, radius=13)

def sky(mode):
    if mode == 'night':
        setup(world='#0B1A33', strength=0.5, sun_rot=(55, 0, -30), sun_power=0.5, resx=RESX)
        ramp = [n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'VALTORGB'][0]
        ramp.color_ramp.elements[0].color = (*lin('#2B3E63'), 1); ramp.color_ramp.elements[1].color = (*lin('#08122A'), 1)
        [o for o in bpy.data.objects if o.type == 'LIGHT'][0].data.color = (0.62, 0.72, 1.0)
        stars()
    elif mode == 'dawn':
        setup(world='#F0A070', strength=0.9, sun_rot=(80, 0, -60), sun_power=2.4, resx=RESX)
        [o for o in bpy.data.objects if o.type == 'LIGHT'][0].data.color = (1.0, 0.8, 0.62)
    elif mode == 'dusk':
        setup(world='#5A3E7A', strength=0.7, sun_rot=(84, 0, 60), sun_power=1.2, resx=RESX)
        ramp = [n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'VALTORGB'][0]
        ramp.color_ramp.elements[0].color = (*lin('#F29A5A'), 1); ramp.color_ramp.elements[1].color = (*lin('#2E2A5A'), 1)
        [o for o in bpy.data.objects if o.type == 'LIGHT'][0].data.color = (1.0, 0.7, 0.5)
    else:
        setup(world='#5FB0EA', strength=1.0, sun_rot=(50, 0, 40), sun_power=3.0, resx=RESX)
    speed_settings()

# ------------------------------------------------------------------ terreno: cráter con lago arriba, valle con el pueblo abajo
def H(x, y):
    r = math.hypot(x - LAKE_C.x, y - LAKE_C.y); ang = math.atan2(y - LAKE_C.y, x - LAKE_C.x)
    side = min(14.0, 0.018 * x * x)
    slope = 0.09 * y
    breach = math.exp(-((ang + PI / 2) / 0.45) ** 2)
    rim = 6.0 * math.exp(-((r - 17) / 5.0) ** 2) * (1 - 0.8 * breach)
    bowl = -6.0 * sm((15 - r) / 6.0)
    return side + slope + rim + bowl + 0.35 * math.sin(0.3 * x) * math.sin(0.25 * y)

def grass_mat():
    if 'grassn' in MATS: return MATS['grassn']
    m = bpy.data.materials.new('grassn'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.12
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*lin('#3E7A2E'), 1); ramp.color_ramp.elements[1].color = (*lin('#7FA845'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    MATS['grassn'] = m; return m

def terrain(size=300, n=130):
    bm = bmesh.new(); step = size / n; vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = -size / 2 + i * step; y = -size / 2 + 20 + j * step
            row.append(bm.verts.new((x, y, H(x, y))))
        vs.append(row)
    for j in range(n):
        for i in range(n): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new('terr'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new('terr', me)); me.materials.append(grass_mat()); return o

LAKE = {}
def lake(col='#1C5E8A'):
    m = bpy.data.materials.new('lakew'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = 0.08
    z = H(0, 40 - 9) * 0 + 0.09 * 40 - 1.2
    o = prim('cylinder', (LAKE_C.x, LAKE_C.y, z), m=m, vertices=64, radius=LAKE_R + 2.5, depth=0.2)
    LAKE.update(obj=o, mat=b, z=z); return o

def gz(x, y): return H(x, y)

def tree(x, y, rnd, s=1.0):
    z = gz(x, y); e = empty((x, y, z))
    prim('cylinder', (0, 0, 1.2 * s), m=mat('#5A3A22', 0.8, key='trunk'), parent=e, vertices=8, radius=0.18 * s, depth=2.4 * s)
    for k in range(3):
        prim('ico_sphere', (rnd.uniform(-.4, .4) * s, rnd.uniform(-.4, .4) * s, (2.6 + k * 0.5) * s), m=mat(rnd.choice(['#2F6B2A', '#3C7F30', '#285C25']), 0.8), parent=e, subdivisions=2, radius=(1.2 - k * 0.2) * s)
    return e

def banana(x, y, rnd):
    z = gz(x, y); e = empty((x, y, z)); L = mat('#4E9A2E', 0.6, key='banl')
    prim('cylinder', (0, 0, 0.8), m=mat('#6E8A3A', 0.7, key='bant'), parent=e, vertices=8, radius=0.14, depth=1.6)
    for k in range(6):
        a = k / 6 * 2 * PI + rnd.uniform(-.2, .2)
        prim('cube', (math.cos(a) * 0.7, math.sin(a) * 0.7, 1.75), rot=(0, -0.5, a), scale=(1.5, 0.45, 0.03), m=L, parent=e, size=1)
    return e

def hut(x, y, rot=0.0, lit=False):
    z = gz(x, y); e = empty((x, y, z - 0.1)); e.rotation_euler = (0, 0, rot)
    prim('cylinder', (0, 0, 1.0), m=mat('#9A6B45', 0.9, key='mud'), parent=e, vertices=20, radius=1.7, depth=2.0)
    prim('cone', (0, 0, 2.9), m=mat('#C9A35A', 0.95, key='thatch'), parent=e, vertices=20, radius1=2.3, depth=2.0)
    prim('cube', (0, -1.66, 0.75), scale=(0.75, 0.12, 1.4), m=mat('#FFC870' if lit else '#1E140C', 0.6, emit=1.5 if lit else 0, key='doorl' if lit else 'door'), parent=e, size=1)
    return e

def village(rnd, n=16, lit=0.0):
    pos = []
    for k in range(n):
        for _ in range(30):
            x = rnd.uniform(-11, 11); y = rnd.uniform(-38, -14)
            if all(math.hypot(x - a, y - b) > 5 for a, b in pos): break
        pos.append((x, y)); hut(x, y, rnd.uniform(-0.5, 0.5) + math.atan2(-x, -1) * 0, lit=rnd.random() < lit)
    for k in range(26):
        x = rnd.uniform(-16, 16); y = rnd.uniform(-44, -8)
        if all(math.hypot(x - a, y - b) > 3 for a, b in pos): banana(x, y, rnd)
    for k in range(70):
        x = rnd.choice([-1, 1]) * rnd.uniform(14, 40); y = rnd.uniform(-60, 70); tree(x, y, rnd, rnd.uniform(0.8, 1.4))
    return pos

def world(mode='night', lake_col='#1C5E8A', lit=0.0, seed=3):
    sky(mode); rnd = random.Random(seed); terrain(); lake(lake_col); pos = village(rnd, lit=lit); return rnd, pos

class Fog:
    """Nube de CO2: bolas blancas translúcidas que bajan del lago por el valle."""
    def __init__(s, n=70, seed=2, col='#E9F1F7', alpha=0.33):
        r = random.Random(seed); m = mat(col, 0.9, emit=0.35, alpha=alpha, key='fog%s' % alpha)
        s.b = [prim('uv_sphere', (0, 0, -50), m=m, segments=12, ring_count=8, radius=1) for _ in range(n)]
        s.p = [(r.uniform(0, 1), r.uniform(-1, 1), r.uniform(0.7, 1.4)) for _ in range(n)]
    def path(s, u):   # 0 = lago, 1 = fondo del valle
        y = LAKE_C.y - 2 - u * 85; return y
    def set(s, front, width=10.0, height=3.0):
        for o, (k, side, sc) in zip(s.b, s.p):
            u = front * k
            if front <= 0.001: o.location = V(0, 0, -50); continue
            y = s.path(u); x = side * width * (0.5 + 0.5 * u)
            o.location = V(x, y, gz(x, y) + 0.6 + height * 0.3)
            g = sc * (2.2 + 3.5 * u) * min(1.0, (front - u + 0.15) / 0.15)
            o.scale = (g * 1.3, g * 1.3, g * 0.45 * height / 3)

def lie(p, x, y, yaw=0.0, side=1):
    p.pose(pos=(x, y, gz(x, y) + 0.25), yaw=0.0, squint=1.0)
    p.root.rotation_euler = (0, side * PI / 2, yaw)

def cow(x, y, lying=False, yaw=0.0):
    z = gz(x, y); e = empty((x, y, z)); C = mat('#8A5A3A', 0.8, key='cow'); W = mat('#EDE6DA', 0.8, key='coww')
    prim('uv_sphere', (0, 0, 1.1), scale=(1.1, 0.5, 0.5), m=C, parent=e, segments=16, ring_count=10, radius=1)
    prim('uv_sphere', (1.15, 0, 1.35), scale=(0.4, 0.3, 0.3), m=W, parent=e, segments=12, ring_count=8, radius=1)
    for sd in (1, -1): prim('cone', (1.15, sd * 0.3, 1.7), rot=(sd * 0.6, 0, 0), m=W, parent=e, vertices=6, radius1=0.06, depth=0.35)
    for lx in (-0.7, 0.7):
        for ly in (-0.3, 0.3): prim('cylinder', (lx, ly, 0.35), m=C, parent=e, vertices=6, radius=0.1, depth=0.7)
    e.rotation_euler = ((PI / 2 - 0.05) if lying else 0, 0, yaw)
    if lying: e.location.z = z + 0.5
    return e

def fx_arrow(col, L=3.0):
    e = empty(); M = mat(col, 0.4, emit=1.5, key='arr' + col)
    prim('cylinder', (0, 0, L / 2), m=M, parent=e, vertices=10, radius=0.18, depth=L)
    prim('cone', (0, 0, L + 0.35), m=M, parent=e, vertices=12, radius1=0.45, depth=0.7)
    return e

# ------------------------------------------------------------------ TOMAS
def A1(fog_front=None):
    """Gancho: la nube blanca baja por el valle y se traga el pueblo dormido."""
    rnd, pos = world('night', lit=0.3); fog = Fog(90)
    cam, tgt = make_cam(24)
    def anim(t):
        fog.set(0.45 + 0.13 * t, 12, 3.5)
        u = sm(t / 4.4); cam.location = V(4, -44, gz(4, -44) + 3.0).lerp(V(2, -47, gz(2, -47) + 3.6), u)
        tgt.location = V(0, 0, 9).lerp(V(0, 5, 10), u)
    return anim

def interior(night=True):
    sky('night'); MD = mat('#8A5E3C', 0.9, key='mudin')
    prim('cylinder', (0, 0, 0), m=mat('#6B4A30', 0.95, key='floorin'), vertices=32, radius=5, depth=0.1)
    for k in range(14):
        a = PI * 0.05 + k / 13 * PI * 0.9
        prim('cube', (math.cos(a) * 4.6, math.sin(a) * 4.6, 1.6), rot=(0, 0, a + PI / 2), scale=(2.3, 0.3, 3.2), m=MD, size=1)
    prim('cube', (-1.2, 1.6, 0.35), scale=(2.6, 1.3, 0.5), m=mat('#6B3E26', 0.7, key='bed'), size=1)
    prim('cube', (-1.1, 1.6, 0.66), scale=(2.0, 1.25, 0.14), m=mat('#C0392B', 0.8, key='blanket'), size=1)
    prim('cube', (-2.2, 1.6, 0.68), scale=(0.5, 0.9, 0.18), m=mat('#EDE6DA', 0.8, key='pillow'), size=1)
    lampb = prim('cylinder', (1.6, 2.6, 0.25), m=mat('#B87333', 0.4, key='lampb'), vertices=12, radius=0.18, depth=0.5)
    flame = prim('uv_sphere', (1.6, 2.6, 0.62), scale=(0.08, 0.08, 0.16), m=mat('#FFB43C', 0.2, emit=6.0, key='flame'), segments=10, ring_count=6, radius=1)
    pl = plight((1.6, 2.4, 0.9), 60, '#FFB060', 0.4)
    plight((0, -1, 3.0), 120, '#8FA8FF', 2.0)
    p = Person(VILL[0]); return p, flame, pl

def A2():
    """Te vas a dormir en tu pueblo."""
    p, flame, pl = interior(); cam, tgt = make_cam(26)
    def anim(t):
        p.pose(pos=(-0.9, 1.6, 0.95), yaw=0, squint=sm((t - 1.2) / 0.6), smile=0.5)
        p.root.rotation_euler = (0, -PI / 2, 0); p.root.location = V(-1.2, 1.6, 0.88)
        flame.scale = (0.08, 0.08, 0.16 + 0.02 * math.sin(t * 17)); pl.data.energy = 60 + 8 * math.sin(t * 13)
        u = sm(t / 3.3); cam.location = V(0.6, -1.4, 1.9).lerp(V(0.1, -0.6, 1.7), u); tgt.location = V(-1.6, 1.6, 0.95)
    return anim

def A3():
    """Corte del lago: agua arriba, capa del fondo cargada de gas."""
    sky('night'); speed_settings()
    G = mat('#6B4A30', 0.9, key='soil'); prim('cube', (0, 0, -6), scale=(40, 8, 12), m=G, size=1)
    prim('cube', (0, 0, 0.3), scale=(40, 8, 0.6), m=grass_mat(), size=1)
    top = prim('cube', (0, 0.0, -1.6), scale=(24, 8.02, 3.2), m=mat('#2E86C1', 0.1, alpha=0.75, key='wtop'), size=1)
    bot = prim('cube', (0, 0.0, -6.0), scale=(24, 8.02, 5.6), m=mat('#123A5C', 0.1, alpha=0.9, key='wbot'), size=1)
    r = random.Random(5); M = mat('#BFEFFF', 0.1, emit=1.2, key='co2b')
    bubs = [prim('uv_sphere', (r.uniform(-11, 11), -4.05, r.uniform(-8.5, -3.6)), m=M, segments=8, ring_count=6, radius=r.uniform(0.08, 0.2)) for _ in range(160)]
    bv = [(b.location.copy(), r.uniform(0, 6)) for b in bubs]
    cam, tgt = make_cam(24)
    def anim(t):
        for b, (p0, ph) in zip(bubs, bv): b.location = p0 + V(0.08 * math.sin(t * 3 + ph), 0, 0.08 * math.cos(t * 4 + ph))
        u = sm(t / 3.6); cam.location = V(0, -30, -2).lerp(V(0, -24, -3.5), u); tgt.location = V(0, 0, -3).lerp(V(0, 0, -5), u)
    return anim

def can(parent=None):
    e = empty((0, 0, 0), parent); R = mat('#D7263D', 0.3, key='can'); Sv = mat('#C9CED4', 0.2, key='canmet')
    prim('cylinder', (0, 0, 1.1), m=R, parent=e, vertices=32, radius=0.66, depth=2.2, smooth=True)
    prim('cylinder', (0, 0, 2.25), m=Sv, parent=e, vertices=32, radius=0.6, depth=0.1)
    prim('cylinder', (0, 0, 0.0), m=Sv, parent=e, vertices=32, radius=0.6, depth=0.1)
    prim('cylinder', (0, 0, 1.5), m=mat('#FFFFFF', 0.4, key='canstripe'), parent=e, vertices=32, radius=0.665, depth=0.22)
    prim('cube', (0.15, 0, 2.31), scale=(0.35, 0.16, 0.03), m=Sv, parent=e, size=1)
    return e

def A4():
    """El mismo gas de los refrescos."""
    setup(world='#2A2A50', strength=0.8, sun_rot=(50, 0, 30), sun_power=2.5, resx=RESX); speed_settings()
    prim('plane', (0, 0, 0), m=mat('#20203A', 0.4, key='tab'), size=60)
    c = can(); c.scale = (1.6,) * 3
    r = random.Random(2); M = mat('#E8F8FF', 0.05, emit=0.4, alpha=0.6, key='fizz')
    bubs = [prim('uv_sphere', (0, 0, 0), m=M, segments=10, ring_count=6, radius=r.uniform(0.05, 0.15)) for _ in range(40)]
    bv = [(r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), r.uniform(0, 1)) for _ in bubs]
    cam, tgt = make_cam(30)
    def anim(t):
        c.rotation_euler = (0, 0, t * 0.6)
        for b, (x, y, ph) in zip(bubs, bv):
            u = (t * 0.6 + ph) % 1.0; b.location = V(x, y, 3.7 + u * 3)
        u = sm(t / 2.9); cam.location = V(0, -7.5, 3.6).lerp(V(0, -6.2, 3.4), u); tgt.location = V(0, 0, 2.6)
    return anim

def A5():
    """El lago es una lata gigante… y algo la agitó."""
    rnd, pos = world('night'); c = can(); c.scale = (9,) * 3
    LAKE['obj'].hide_render = False
    cam, tgt = make_cam(24)
    def anim(t):
        rise = eo(t / 0.9); k = sm((t - 2.0) / 0.3)
        c.location = V(0, 40, LAKE['z'] - 20 * (1 - rise)) + shake(t, 2.0, 2.1, 0.9 * k)
        c.rotation_euler = (0.12 * k * math.sin(t * 30), 0.12 * k * math.cos(t * 26), 0)
        u = sm(t / 4.1); cam.location = V(30, -12, 26).lerp(V(26, -6, 22), u) + shake(t, 2.0, 2.1, 0.3); tgt.location = V(0, 40, 10)
    return anim

def A6():
    """21 de agosto de 1986: el lago explota."""
    rnd, pos = world('night'); cam, tgt = make_cam(24)
    W = mat('#CFEFFF', 0.2, emit=0.4, alpha=0.6, key='spray')
    col = prim('cylinder', (0, 40, 0), m=W, vertices=24, radius=4, depth=1)
    dome = prim('uv_sphere', (0, 40, 0), m=mat('#E9F1F7', 0.9, emit=0.4, alpha=0.4, key='dome'), segments=24, ring_count=12, radius=1)
    r = random.Random(7); drops = [prim('ico_sphere', (0, 0, 0), m=W, subdivisions=1, radius=r.uniform(0.3, 0.8)) for _ in range(40)]
    dv = [(r.uniform(0, 2 * PI), r.uniform(4, 14), r.uniform(10, 30)) for _ in drops]
    def anim(t):
        z0 = LAKE['z']; k = max(0.0, t - 0.8)
        h = 45 * eo(k / 1.2); col.location = V(0, 40, z0 + h / 2); col.scale = (1 + 0.3 * k, 1 + 0.3 * k, max(0.01, h)); col.hide_render = t < 0.8
        g = 4 + 14 * eo(k / 2.5); dome.location = V(0, 40, z0 + 2); dome.scale = (g, g, g * 0.55); dome.hide_render = t < 0.9
        for d, (a, sp, up) in zip(drops, dv):
            d.location = V(math.cos(a) * sp * k, 40 + math.sin(a) * sp * k, z0 + up * k - 9 * k * k); d.hide_render = t < 0.8 or d.location.z < z0 - 1
        u = sm(t / 4.0); cam.location = V(20, -14, 16).lerp(V(24, -22, 20), u) + shake(t, 0.8, 1.6, 0.5); tgt.location = V(0, 40, 14)
    return anim

def A7():
    """La nube sale a casi 100 km/h."""
    rnd, pos = world('night'); fog = Fog(80, seed=4); cam, tgt = make_cam(22)
    up = [prim('uv_sphere', (0, 0, 0), m=MATS['fog0.33'], segments=12, ring_count=8, radius=1) for _ in range(20)]
    r = random.Random(9); uv = [(r.uniform(-8, 8), r.uniform(32, 48), r.uniform(0, 1)) for _ in up]
    def anim(t):
        fog.set(0.05 + 0.18 * t, 9, 4)
        for o, (x, y, ph) in zip(up, uv):
            u = ((t * 0.9 + ph) % 1.0); o.location = V(x * (0.6 + u), y, LAKE['z'] + 2 + u * 30); s = 3 + 5 * u; o.scale = (s, s, s * 0.6)
        u = sm(t / 2.8); cam.location = V(-36, 6, 18).lerp(V(-32, 12, 16), u) + shake(t, 0, 2.8, 0.15); tgt.location = V(0, 34, 10)
    return anim

def A8():
    """Pesa más que el aire: baja por el valle directo a los pueblos."""
    rnd, pos = world('night', lit=0.3); fog = Fog(110, seed=6); cam, tgt = make_cam(20)
    arr = fx_arrow('#FF4D4D', 8)
    def anim(t):
        fog.set(0.15 + 0.17 * t, 12, 3.5)
        y = 18 - 22 * sm(t / 3.8); arr.location = V(0, y, gz(0, y) + 9); arr.rotation_euler = (PI / 2 + 0.25, 0, 0)
        u = sm(t / 4.1); cam.location = V(46, -60, 48).lerp(V(40, -54, 42), u); tgt.location = V(0, 0, 0)
    return anim

def A9():
    """No la ves venir: entra a la casa mientras duermes."""
    p, flame, pl = interior(); cam, tgt = make_cam(26)
    r = random.Random(3); M = mat('#E9F1F7', 0.9, emit=0.3, alpha=0.18, key='fogin')
    puffs = [prim('uv_sphere', (0, 0, 0), m=M, segments=12, ring_count=8, radius=1) for _ in range(26)]
    pv = [(r.uniform(-4, 4), r.uniform(-1, 3), r.uniform(0, 1)) for _ in puffs]
    def anim(t):
        p.pose(pos=(0, 0, 0), yaw=0, squint=1.0); p.root.rotation_euler = (0, -PI / 2, 0); p.root.location = V(-1.2, 1.6, 0.88)
        k = sm(t / 2.6)
        for o, (x, y, ph) in zip(puffs, pv):
            o.location = V(x * k, -3 + (y + 3) * k, 0.1 + 0.1 * math.sin(t * 2 + ph * 6)); s = 0.4 + 0.9 * k; o.scale = (s * 1.4, s, s * 0.25)
        fl = max(0.0, 1 - sm((t - 1.6) / 0.5)); flame.scale = (0.08 * fl + 0.001, 0.08 * fl + 0.001, 0.16 * fl + 0.001); pl.data.energy = 60 * fl + 4
        u = sm(t / 2.8); cam.location = V(2.2, -2.6, 2.6).lerp(V(1.6, -2.0, 2.4), u); tgt.location = V(-0.8, 1.2, 0.6)
    return anim

def A10():
    """Por la mañana: silencio, animales tirados (contadores en el montaje)."""
    rnd, pos = world('dawn'); cam, tgt = make_cam(26)
    for (x, y, yaw) in ((5, -20, 0.4), (8, -24, 1.9), (3, -27, -0.7), (-6, -23, 2.6), (10, -30, 0.2), (-4, -31, 1.1)):
        cow(x, y, lying=True, yaw=yaw)
    birds = [prim('cone', (rnd.uniform(-6, 10), rnd.uniform(-30, -18), 0), rot=(PI / 2, 0, rnd.uniform(0, 6)), m=mat('#2A2A2A', 0.7, key='bird'), vertices=4, radius1=0.15, depth=0.4) for _ in range(8)]
    for b in birds: b.location.z = gz(b.location.x, b.location.y) + 0.1
    def anim(t):
        u = sm(t / 4.2); cam.location = V(6, -10, gz(6, -10) + 13).lerp(V(6, -12, gz(6, -12) + 11), u); tgt.location = V(3, -26, gz(3, -26) + 0.5)
    return anim

def A11():
    """El lago azul amanece rojo."""
    rnd, pos = world('dawn', lake_col='#1C5E8A'); cam, tgt = make_cam(24)
    b = LAKE['mat']; blue = lin('#2A7AB0'); red = lin('#9A3A1E')
    def anim(t):
        k = sm((t - 0.5) / 1.6); b.inputs['Base Color'].default_value = (*[blue[i] + (red[i] - blue[i]) * k for i in range(3)], 1)
        u = sm(t / 2.7); cam.location = V(-14, 14, 26).lerp(V(-12, 18, 24), u); tgt.location = V(0, 40, LAKE['z'])
    return anim

def A12():
    """¿Qué la agitó? Nadie lo sabe."""
    rnd, pos = world('day', lake_col='#7A3A22'); cam, tgt = make_cam(28)
    sci = Person(dict(shirt='#FFFFFF', pants='#2F4A7A', glasses=True))
    qs = []
    for k in range(3):
        cu = bpy.data.curves.new('q', 'FONT'); cu.body = '?'; cu.size = 1.0; cu.extrude = 0.08; cu.align_x = 'CENTER'
        o = link(bpy.data.objects.new('q', cu)); o.data.materials.append(mat('#FFD23F', 0.4, emit=1.5, key='qm')); o.rotation_euler = (PI / 2, 0, 0); qs.append(o)
    x0, y0 = 0.0, 24.0
    def anim(t):
        z = gz(x0, y0); sci.pose(pos=(x0, y0, z), yaw=PI * 0.95, armR=(-2.6, 0.2, 0.3, -2.0), worry=0.7, look=(0.3, 0.5), nod=-0.2)
        for i, o in enumerate(qs):
            s = eo((t - 0.3 - i * 0.35) / 0.3); o.scale = (s + 0.001,) * 3; o.location = V(x0 - 0.8 + i * 0.8, y0 - 0.2, z + 2.4 + i * 0.25 + 0.1 * math.sin(t * 4 + i))
        u = sm(t / 2.8); cam.location = V(x0 + 1.6, y0 - 4.6, z + 1.8).lerp(V(x0 + 1.2, y0 - 4.0, z + 1.8), u); tgt.location = V(x0, y0 + 2, z + 1.6)
    return anim

def A13():
    """Tubos que sacan el gas poco a poco (fuente en medio del lago)."""
    rnd, pos = world('day'); cam, tgt = make_cam(24)
    z0 = LAKE['z']
    raft = prim('cube', (0, 40, z0 + 0.2), scale=(3, 3, 0.4), m=mat('#E0E3E8', 0.5, key='raft'), size=1)
    prim('cylinder', (0, 40, z0 - 4), m=mat('#7A828C', 0.3, key='pipe'), vertices=12, radius=0.25, depth=9)
    W = mat('#E8F7FF', 0.2, emit=0.3, alpha=0.7, key='jet')
    jet = prim('cylinder', (0, 40, z0 + 6), m=W, vertices=12, radius=0.35, depth=12)
    r = random.Random(4); drops = [prim('ico_sphere', (0, 0, 0), m=W, subdivisions=1, radius=r.uniform(0.15, 0.35)) for _ in range(40)]
    dv = [(r.uniform(0, 2 * PI), r.uniform(1, 3), r.uniform(0, 1)) for _ in drops]
    def anim(t):
        jet.scale.z = 1 + 0.05 * math.sin(t * 20)
        for d, (a, sp, ph) in zip(drops, dv):
            u = (t * 0.7 + ph) % 1.0; d.location = V(math.cos(a) * sp * u * 2, 40 + math.sin(a) * sp * u * 2, z0 + 12 + 6 * u - 18 * u * u)
        u = sm(t / 5.0); cam.location = V(9, 29, z0 + 3.5).lerp(V(7, 32, z0 + 3), u); tgt.location = V(0, 40, z0 + 7)
    return anim

def A14():
    """Lago Kivu: mucho más grande, con unos 2 millones de personas alrededor."""
    sky('dusk'); speed_settings()
    prim('plane', (0, 0, -0.3), m=mat('#3F6A3A', 0.9, key='kivuland'), size=900)
    lk = prim('cylinder', (0, 120, -0.2), scale=(1.0, 1.9, 1), m=mat('#24456E', 0.08, key='kivu'), vertices=64, radius=70, depth=0.3)
    r = random.Random(8); L = mat('#FFD27A', 0.3, emit=8.0, key='town')
    lights = []
    for k in range(420):
        a = r.uniform(0, 2 * PI); d = r.uniform(1.02, 1.25)
        x = math.cos(a) * 70 * d; y = 120 + math.sin(a) * 133 * d
        lights.append(prim('ico_sphere', (x + r.uniform(-2, 2), y + r.uniform(-2, 2), 0.3), m=L, subdivisions=1, radius=r.uniform(0.3, 0.7)))
    rnd = random.Random(2)
    for k in range(60): tree(rnd.uniform(-150, 150), rnd.uniform(-60, -20), rnd, 2.0)
    cam, tgt = make_cam(24)
    def anim(t):
        on = 0.3 + 0.7 * sm((t - 0.5) / 3.0)
        for i, o in enumerate(lights): o.hide_render = (i % 10) / 10 > on
        u = sm(t / 5.6); cam.location = V(-40, -90, 70).lerp(V(-30, -70, 60), u); tgt.location = V(0, 110, 0)
    return anim

def A15():
    """El amigo que agita el refresco… y le explota en la cara."""
    sky('day'); terrain(); lake(); rnd = random.Random(1)
    for k in range(4): hut(rnd.uniform(-8, 8), rnd.uniform(-30, -22))
    x0, y0 = 0.0, -14.0; z = gz(x0, y0)
    p = Person(dict(shirt='#2E86DE', pants='#2B2B33', hat='cap_usa' if False else None))
    c = can(); c.scale = (0.2,) * 3
    r = random.Random(3); M = mat('#F4E6C8', 0.3, alpha=0.8, key='foam2')
    spray = [prim('uv_sphere', (0, 0, 0), m=M, segments=8, ring_count=6, radius=r.uniform(0.05, 0.12)) for _ in range(40)]
    sv = [(r.uniform(-0.6, 0.6), r.uniform(-1.2, -0.4), r.uniform(0.6, 1.8), r.uniform(0, 1)) for _ in spray]
    cam, tgt = make_cam(30)
    def anim(t):
        shaking = t < 2.2; sh = math.sin(t * 28) if shaking else 0
        pop = sm((t - 2.4) / 0.1)
        p.pose(pos=(x0, y0, z), yaw=0.0, armR=(-1.3 + 0.35 * sh, 0.2, 0, -0.9), smile=1 - pop, squint=0.5 * (1 - pop), wide=pop, mouth=pop * 0.8, worry=pop)
        hp = p.hand_pos('R'); c.location = hp + V(0, -0.1, -0.15); c.rotation_euler = (0.3 * sh, 0, 0)
        top = c.location + V(0, 0, 0.47)
        for o, (vx, vy, vz, ph) in zip(spray, sv):
            u = ((t - 2.4) * 1.6 + ph * 0.3); o.hide_render = t < 2.4
            o.location = top + V(vx * u, -0.2 + 0.6 * u * 0 + vy * u * 0.2 + 0.0, vz * u * 0.6 - 0.8 * u * u) + V(0, 0.25 * u, 0)
        u = sm(t / 4.0); cam.location = V(x0 + 1.0, y0 - 3.2, z + 1.7).lerp(V(x0 + 0.7, y0 - 2.8, z + 1.7), u); tgt.location = V(x0, y0, z + 1.3)
    return anim

# ------------------------------------------------------------------ render
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib3d.MATS.clear(); lib3d.OUTLINE = None; LAKE.clear()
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
