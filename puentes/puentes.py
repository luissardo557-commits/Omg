# "Puentes de raíces vivas" — explicativo problema→solución en una selva 3D (Meghalaya, India).
# Uso: blender -b -P puentes.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sahara'))
import bpy, bmesh, math, random
from mathutils import Vector
import lib3d
from lib3d import *
from people import Person, outlined
import sahara as SA

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT = argv[0]; OUT = argv[1]
RESX = int(argv[2]) if len(argv) > 2 else 540
FSTART = int(argv[3]) if len(argv) > 3 else 0
FEND = int(argv[4]) if len(argv) > 4 else 10 ** 6
PI = math.pi; FPS = 24
# duración de cada toma = la mayor entre la voz de Mauricio y la de Kokoro (+0.3 s)
SHOTS = {'B1': 3.66, 'B2': 3.5, 'B3': 3.82, 'B4': 4.16, 'B5': 2.68, 'B6': 5.8, 'B7': 3.36, 'B8': 5.02, 'B9': 3.32,
         'B10': 5.56, 'B11': 6.26, 'B12': 4.94, 'B13': 2.28, 'B14': 5.94, 'B15': 6.55}
KHASI = dict(shirt='#D9A441', pants='#3A3A44', collar='#B8862E')
KHASI2 = dict(shirt='#B8402F', pants='#2B2B33', collar='#E8E0CC')
WOMAN = dict(shirt='#7E3FA0', pants='#5A2E70', hat='bun')
KID = dict(shirt='#2F8F5B', pants='#2B2B33')
WATER_Z = 0.55
DECK = 2.95

# ------------------------------------------------------------------ terreno
def gz(x, y):
    ay = abs(y); k = sm((ay - 3.2) / 2.3)
    bank = 3.0 * k - 0.6 * (1 - k)
    wob = (1.2 * math.sin(0.13 * x + 0.2 * y) + 0.8 * math.sin(0.07 * x - 0.11 * y)) * sm((ay - 7) / 10)
    hills = 16 * sm((ay - 18) / 45) + 5 * sm((ay - 30) / 30) * (0.5 + 0.5 * math.sin(0.05 * x + 1))
    edge = 0.25 * math.sin(0.8 * x) * k * (1 - sm((ay - 6) / 2))
    return bank + wob + hills + edge

def grass_mat():
    if 'grass' in MATS: return MATS['grass']
    m = bpy.data.materials.new('grass'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.12; nz.inputs['Detail'].default_value = 4
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*lin('#3E7A2E'), 1); ramp.color_ramp.elements[1].color = (*lin('#6FA83A'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 1.3; mr.inputs['From Max'].default_value = 2.3
    nt.links.new(tc.outputs['Object'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.inputs['Color1'].default_value = (*lin('#6B5A45'), 1)
    nt.links.new(mr.outputs['Result'], mix.inputs['Fac']); nt.links.new(ramp.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.3
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 6
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    MATS['grass'] = m; return m

def terrain(size=300, n=150):
    bm = bmesh.new(); step = size / n; vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = -size / 2 + i * step; y = -size / 2 + j * step
            row.append(bm.verts.new((x, y, gz(x, y))))
        vs.append(row)
    for j in range(n):
        for i in range(n): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new('ground'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new('ground', me)); me.materials.append(grass_mat())
    # orillas de roca/barro
    return o

WATER = {}
def water():
    m = bpy.data.materials.new('water'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin('#3E8C8A'), 1); b.inputs['Roughness'].default_value = 0.12
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    o = prim('cube', (0, 0, WATER_Z - 2), scale=(300, 8.6, 4), m=m, size=1)
    WATER.update(obj=o, map=mp, bsdf=b)
    foam = [prim('uv_sphere', (0, 0, 0), scale=(1, 0.5, 0.15), m=mat('#E8F4F0', 0.6, key='foam'), segments=8, ring_count=5, radius=0.25) for _ in range(40)]
    WATER['foam'] = foam
    return o

def flow(t, speed=1.0, level=0.0):
    WATER['map'].inputs['Location'].default_value[0] = -t * 0.9 * speed
    WATER['obj'].location.z = WATER_Z - 2 + level
    r = random.Random(7)
    for i, f in enumerate(WATER['foam']):
        x0 = r.uniform(-40, 40); y = r.uniform(-3.2, 3.2)
        f.location = (((x0 + t * 2.2 * speed + 40) % 80) - 40, y, WATER_Z + level + 0.02)

def rock(x, y, s, rnd, z=None):
    zz = gz(x, y) if z is None else z
    o = prim('ico_sphere', (x, y, zz + s * 0.1), rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)),
             scale=(s, s * rnd.uniform(0.7, 1.0), s * rnd.uniform(0.5, 0.7)), m=mat(rnd.choice(['#7E8279', '#6E716A', '#8C8F86']), 0.9), subdivisions=2, radius=1)
    if rnd.random() < 0.6:
        prim('ico_sphere', (x, y, zz + s * 0.45), scale=(s * 0.8, s * 0.7, s * 0.25), m=mat('#4F8A33', 0.9, key='moss'), subdivisions=1, radius=1)
    return o

LEAF = ['#2F6B2A', '#3C7F2E', '#4E9A3C', '#5BAA45', '#2A5E2F']
def tree(x, y, h, rnd):
    z = gz(x, y); T = mat(rnd.choice(['#6B4A2E', '#5A3E28', '#7A5838']), 0.9)
    prim('cylinder', (x, y, z + h / 2), m=T, vertices=7, radius=0.25 + h * 0.02, depth=h)
    for k in range(3):
        prim('ico_sphere', (x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), z + h + rnd.uniform(-0.8, 0.8)),
             scale=(1, 1, rnd.uniform(0.6, 0.85)), m=mat(rnd.choice(LEAF), 0.8), subdivisions=1, radius=rnd.uniform(1.6, 2.6) * h / 9)

def fern(x, y, rnd, s=1.0):
    z = gz(x, y); e = empty((x, y, z)); L = mat(rnd.choice(['#3C8A35', '#4FA040']), 0.7)
    for k in range(7):
        a = k / 7 * 2 * PI + rnd.uniform(-0.2, 0.2); f = empty((0, 0, 0.1), e); f.rotation_euler = (0, 0, a)
        prim('cube', (0.5 * s, 0, 0.25 * s), rot=(0, -0.6, 0), scale=(1.0 * s, 0.25 * s, 0.02), m=L, parent=f, size=1)
    return e

def banana(x, y, rnd):
    z = gz(x, y); L = mat('#6DB33F', 0.6, key='banana')
    prim('cylinder', (x, y, z + 1.2), m=mat('#7C8C3A', 0.8, key='bant'), vertices=8, radius=0.15, depth=2.4)
    for k in range(6):
        e = empty((x, y, z + 2.4)); e.rotation_euler = (0, 0, k / 6 * 2 * PI + rnd.uniform(-0.3, 0.3))
        prim('cube', (0.9, 0, 0.2), rot=(0, -0.35, 0), scale=(1.9, 0.55, 0.02), m=L, parent=e, size=1)

def hut(x, y, rnd, s=1.0):
    z = gz(x, y)
    prim('cube', (x, y, z + 1.1 * s), scale=(3.2 * s, 2.6 * s, 2.2 * s), m=mat(rnd.choice(['#C9A97A', '#B89466']), 0.9), size=1)
    roof = prim('cone', (x, y, z + 3.0 * s), rot=(0, 0, PI / 4), scale=(1.45, 1.2, 1), m=mat('#8C6B3A', 0.95, key='thatch'), vertices=4, radius1=2.9 * s, depth=1.8 * s)
    prim('cube', (x, y - 1.31 * s, z + 0.8 * s), scale=(0.7 * s, 0.06, 1.4 * s), m=mat('#3A2414', 0.9, key='door'), size=1)

def ficus(x, y, s=1.0, n_aerial=18, rnd=None):
    """Árbol ficus con raíces aéreas. Devuelve (raíces_aéreas)."""
    rnd = rnd or random.Random(3); z = gz(x, y); T = mat('#6E5B4A', 0.85, key='ficust')
    prim('cylinder', (x, y, z + 4.5 * s), m=T, vertices=12, radius=0.9 * s, depth=9 * s)
    for k in range(6):
        a = k / 6 * 2 * PI; e = empty((x + math.cos(a) * 0.7 * s, y + math.sin(a) * 0.7 * s, z + 0.6 * s)); e.rotation_euler = (0, 0, a)
        prim('cube', (0.4 * s, 0, 0.6 * s), rot=(0, -0.5, 0), scale=(1.4 * s, 0.25 * s, 1.6 * s), m=T, parent=e, size=1)
    for k in range(5):
        a = k / 5 * 2 * PI + 0.3; e = empty((x, y, z + 7.5 * s)); e.rotation_euler = (0, 0, a)
        prim('cylinder', (1.6 * s, 0, 0.6 * s), rot=(0, 1.2, 0), m=T, parent=e, vertices=8, radius=0.3 * s, depth=3.6 * s)
    for k in range(9):
        a = k / 9 * 2 * PI
        prim('ico_sphere', (x + math.cos(a) * 3.2 * s, y + math.sin(a) * 3.2 * s, z + 10 * s + rnd.uniform(-1, 1.2)), scale=(1, 1, 0.7),
             m=mat(rnd.choice(LEAF[:3]), 0.8), subdivisions=2, radius=2.6 * s)
    prim('ico_sphere', (x, y, z + 12 * s), scale=(1, 1, 0.7), m=mat(LEAF[1], 0.8), subdivisions=2, radius=3.4 * s)
    aer = []
    for k in range(n_aerial):
        a = rnd.uniform(0, 2 * PI); r = rnd.uniform(1.4, 3.6) * s; top = z + rnd.uniform(7.0, 8.6) * s
        p0 = V(x + math.cos(a) * r, y + math.sin(a) * r, top)
        c = root_curve([p0, p0 + V(rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), -(top - z) * 0.5), V(p0.x + rnd.uniform(-.5, .5), p0.y + rnd.uniform(-.5, .5), z - 0.2)], 0.045 * s)
        aer.append(c)
    return aer

# ------------------------------------------------------------------ raíces (curvas con bisel animable)
ROOTM = {}
def root_mat():
    if 'm' in ROOTM: return ROOTM['m']
    m = bpy.data.materials.new('root'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.85
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*lin('#4A3424'), 1); ramp.color_ramp.elements[1].color = (*lin('#8A6A4A'), 1)
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Emission Color'].default_value = (*lin('#7DFF6A'), 1); b.inputs['Emission Strength'].default_value = 0.0
    ROOTM.update(m=m, b=b); return m
def root_glow(k): root_mat(); ROOTM['b'].inputs['Emission Strength'].default_value = k

def root_curve(pts, r, res=12):
    cd = bpy.data.curves.new('root', 'CURVE'); cd.dimensions = '3D'; cd.bevel_depth = r; cd.bevel_resolution = 2
    cd.use_fill_caps = True; cd.resolution_u = res
    sp = cd.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q.x, q.y, q.z, 1)
    sp.use_endpoint_u = True; sp.order_u = min(4, len(pts))
    o = link(bpy.data.objects.new('root', cd)); cd.materials.append(root_mat())
    return o

def grow(o, k, r=None):
    o.data.bevel_factor_end = max(0.0, min(1.0, k)); o.hide_render = k <= 0.001
    if r is not None: o.data.bevel_depth = r

def deck_z(y, z0=DECK, sag=0.45, half=5.6):
    u = max(-1, min(1, y / half)); return z0 - sag * (1 - u * u)

class Bridge:
    """Puente de raíces: raíces principales (piso + barandas), tejido cruzado y piedras."""
    def __init__(s, z0=DECK, x0=0.0, rnd=None, stones=True):
        rnd = rnd or random.Random(11); s.main = []; s.weave = []; s.stones = []
        ys = [-8.0, -6.6, -5.4, -3.0, 0.0, 3.0, 5.4, 6.6, 8.0]
        def path(x, dz, sag):
            pts = []
            for y in ys:
                zz = deck_z(y, z0, sag) + dz if abs(y) < 5.6 else gz(x0 + x, y) + (0.3 + dz * 0.4 if abs(y) < 7 else -0.3)
                pts.append(V(x0 + x + 0.08 * math.sin(y * 1.7 + x * 5), y, zz))
            return pts
        for x in (-0.55, -0.2, 0.2, 0.55): s.main.append((root_curve(path(x, 0.0, 0.45), 0.07), 0.07))
        for x in (-1.15, 1.15): s.main.append((root_curve(path(x, 1.15, 0.35), 0.06), 0.06))
        for y in [i * 0.8 - 4.8 for i in range(13)]:
            for sd in (-1, 1):
                a = V(x0 + sd * 1.15, y, deck_z(y, z0, 0.35) + 1.15); b = V(x0 + sd * 0.55, y + 0.4, deck_z(y + 0.4, z0, 0.45))
                s.weave.append(root_curve([a, a.lerp(b, 0.5) + V(sd * 0.15, 0, 0), b], 0.035))
            a = V(x0 - 0.55, y, deck_z(y, z0) + 0.02); b = V(x0 + 0.55, y + 0.5, deck_z(y + 0.5, z0) + 0.02)
            s.weave.append(root_curve([a, a.lerp(b, 0.5) + V(0, 0, 0.05), b], 0.03))
        if stones:
            for i in range(26):
                y = -5.0 + i * 0.4
                st = prim('ico_sphere', (x0 + rnd.uniform(-0.15, 0.15), y, deck_z(y, z0) + 0.07), rot=(0, 0, rnd.uniform(0, 3)),
                          scale=(0.42, 0.22, 0.06), m=mat(rnd.choice(['#8C8F86', '#7E8279', '#9A9C92']), 0.9), subdivisions=1, radius=1)
                s.stones.append(st)
    def set(s, grow_k=1.0, thick=1.0, weave=1.0, stones=1.0):
        for i, (o, r) in enumerate(s.main): grow(o, grow_k, r * thick)
        n = len(s.weave)
        for i, o in enumerate(s.weave): grow(o, sm((weave * n - i * 0.6) / 3.0), 0.035 * thick)
        for i, st in enumerate(s.stones): st.hide_render = stones * len(s.stones) <= i

def guides(x_list=(-0.55, -0.2, 0.2, 0.55, -1.15, 1.15), z0=DECK):
    """Troncos de palmera huecos que cruzan el río (guías para las raíces)."""
    out = []
    for x in x_list:
        dz = 1.15 if abs(x) > 1 else 0.0
        e = empty((x, 0, 0))
        pts = [V(0, y, deck_z(y, z0, 0.35 if dz else 0.45) + dz) for y in (-6.0, -3.0, 0.0, 3.0, 6.0)]
        c = bpy.data.curves.new('guide', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 0.13; c.bevel_resolution = 3; c.resolution_u = 8
        sp = c.splines.new('NURBS'); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (q.x, q.y, q.z, 1)
        sp.use_endpoint_u = True; sp.order_u = 4
        o = link(bpy.data.objects.new('guide', c)); c.materials.append(mat('#A88D5E', 0.7, key='areca')); o.parent = e
        prim('cylinder', (0, -6.0, deck_z(-6, z0) + dz), rot=(PI / 2, 0, 0), m=mat('#2A1D12', 0.9, key='hollow'), parent=e, vertices=12, radius=0.1, depth=0.03)
        out.append(e)
    return out

# ------------------------------------------------------------------ mundo
def world(mode='day', rnd_seed=5, ficus_both=True, village=True):
    if mode == 'day': setup(world='#6FB0DE', strength=0.95, sun_rot=(48, 0, 30), sun_power=3.0, resx=RESX)
    elif mode == 'rain': setup(world='#6C7A86', strength=0.55, sun_rot=(60, 0, 30), sun_power=0.9, resx=RESX)
    elif mode == 'dusk': setup(world='#E7A46A', strength=0.8, sun_rot=(78, 0, -60), sun_power=2.4, resx=RESX)
    e = bpy.context.scene.eevee; e.taa_render_samples = 8; e.use_soft_shadows = False; e.shadow_cascade_size = '1024'
    rnd = random.Random(rnd_seed)
    terrain(); water()
    sun = [o for o in bpy.data.objects if o.type == 'LIGHT'][0]
    if mode == 'dusk': sun.data.color = (1.0, 0.72, 0.45)
    for k in range(30):
        x = rnd.uniform(-45, 45); y = rnd.uniform(-3.0, 3.0)
        if abs(x) < 3: continue
        rock(x, y, rnd.uniform(0.4, 1.1), rnd, z=WATER_Z - 0.2)
    for k in range(40):
        x = rnd.uniform(-50, 50); y = rnd.choice([-1, 1]) * rnd.uniform(5.5, 9)
        if abs(x) < 3.5: continue
        rock(x, y, rnd.uniform(0.3, 0.8), rnd)
    for k in range(170):
        x = rnd.uniform(-90, 90); ay = rnd.uniform(7, 80); y = rnd.choice([-1, 1]) * ay
        if abs(x) < 6 and ay < 16: continue
        tree(x, y, rnd.uniform(7, 13), rnd)
    for k in range(70):
        x = rnd.uniform(-35, 35); y = rnd.choice([-1, 1]) * rnd.uniform(5.8, 14)
        if abs(x) < 2.2: continue
        (fern if rnd.random() < 0.65 else banana)(x, y, rnd)
    # escalones de piedra hacia el puente
    for sd in (-1, 1):
        for k in range(6):
            y = sd * (8.6 + k * 0.9); prim('cube', (0.0, y, gz(0, y) + 0.05), scale=(1.4, 0.7, 0.18), m=mat('#8C8F86', 0.9, key='step'), size=1)
    if village:
        for (x, y) in [(-9, 19), (8, 21), (-3, 27), (14, 30), (-15, 31), (4, 36)]: hut(x, y, rnd)
    for k in range(14):   # montañas lejanas con bruma
        a = k / 14
        prim('ico_sphere', (-260 + a * 520 + rnd.uniform(-20, 20), rnd.choice([1, -1]) * rnd.uniform(160, 220), -10), scale=(1.4, 1, 0.75),
             m=mat(rnd.choice(['#5E8C7A', '#6E9A88', '#7FA898']), 0.95), subdivisions=3, radius=rnd.uniform(45, 70))
    for k in range(8):
        prim('ico_sphere', (rnd.uniform(-120, 120), rnd.uniform(20, 160), rnd.uniform(40, 60)), scale=(3, 1.5, 0.6),
             m=mat('#F4F6F8' if mode != 'rain' else '#8A949C', 0.9, emit=0.15), subdivisions=2, radius=rnd.uniform(5, 9))
    aerA = ficus(3.4, -10.2, 1.0, rnd=random.Random(21))
    aerB = ficus(-2.8, 10.4, 0.9, rnd=random.Random(22)) if ficus_both else []
    return rnd, aerA, aerB

def rain_streaks(n=420, c=V(0, -6, 3), box=(14, 14, 10)):
    M = mat('#D8E6F0', 0.2, alpha=0.4, key='rain'); r = random.Random(4); out = []
    for k in range(n):
        o = prim('cylinder', (0, 0, 0), m=M, vertices=4, radius=0.012, depth=0.7)
        out.append((o, V(r.uniform(-box[0], box[0]), r.uniform(-box[1], box[1]), 0), r.uniform(0, box[2])))
    def upd(t, on=1.0):
        for o, off, ph in out:
            o.location = c + off + V(0, 0, box[2] - ((t * 14 + ph) % box[2])); o.hide_render = on < 0.5
    return upd

def drops_plane():
    pass

def crowd(n, rnd):
    fits = [KHASI, KHASI2, WOMAN, KID]; out = []
    for i in range(n):
        p = Person(fits[i % len(fits)]); out.append(p)
    return out

def on_deck(p, y, x, t, yaw=0.0, walk_speed=1.0, **kw):
    z = deck_z(y) + 0.07 if abs(y) < 5.6 else gz(x, y)
    p.pose(pos=(x, y, z), yaw=yaw, walk=t * 7 * walk_speed, amp=0.9 if walk_speed else 0.0, **kw)

def hide_people(ps):
    for p in ps: p.root.location = V(0, -500, -80)

def camg(x, y, h): return V(x, y, gz(x, y) + h)
P0 = (-2.2, -6.8)
def p0(): return (P0[0], P0[1], gz(*P0))

# ------------------------------------------------------------------ TOMAS
def B1():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    p = Person(KHASI); cam, tgt = make_cam(28)
    def anim(t):
        flow(t)
        p.pose(pos=p0(), yaw=PI - 0.25, worry=sm((t - 1.5) / 0.4), armR=(-2.6, 0.2, 0, -1.4) if t > 1.8 else None, look=(0, 0.3))
        u = sm(t / 3.6)
        cam.location = V(-14, -70, 45).lerp(camg(-3.6, -11.6, 2.3), u); tgt.location = V(0, 12, 6).lerp(V(-0.8, 3, 3.2), u)
    return anim

def B2():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    p = Person(KHASI); cam, tgt = make_cam(28)
    logs = [prim('cylinder', (x, 0, DECK - 0.05), rot=(PI / 2, 0, 0), m=mat('#9A6B3F', 0.8, key='log'), vertices=10, radius=0.17, depth=12.5) for x in (-0.45, 0.45)]
    planks = [prim('cube', (0, -5.6 + i * 0.5, DECK + 0.15), scale=(1.4, 0.42, 0.08), m=mat('#B88A55', 0.8, key='plank'), size=1) for i in range(23)]
    for o in logs: outlined(o, 1.04)
    def anim(t):
        flow(t)
        for i, o in enumerate(logs): o.location.x = (-0.45, 0.45)[i] + 0; o.location.z = DECK - 0.05 + 6 * (1 - eo((t - 0.1 - i * 0.15) / 0.5))
        for i, pl in enumerate(planks):
            k = eo((t - 0.6 - i * 0.04) / 0.25); pl.scale = (1.4 * max(k, 0.001), 0.42 * max(k, 0.001), 0.08)
        walk = max(0.0, t - 1.9)
        y = -6.4 + walk * 1.5
        p.pose(pos=(0.0, y, DECK + 0.2 if y > -5.6 else gz(0, y)), yaw=PI, walk=walk * 8, amp=0.8 if t > 1.9 else 0, smile=1, squint=0.3,
               armR=(-1.3, 0.2, 0, -0.3) if t < 1.9 else None)
        u = sm(t / 3.5); cam.location = V(6.0, -1.5, 5.0).lerp(V(5.0, -0.5, 4.6), u); tgt.location = V(0, -3.0, 2.8)
    return anim

def B3():
    rnd, aA, aB = world('rain')
    for c in aA + aB: grow(c, 1.0)
    p = Person(KHASI); cam, tgt = make_cam(28)
    planks = [prim('cube', (0, -5.6 + i * 0.5, DECK + 0.15), scale=(1.4, 0.42, 0.08), m=mat('#B88A55', 0.8, key='plank'), size=1) for i in range(23)]
    for x in (-0.45, 0.45): prim('cylinder', (x, 0, DECK - 0.05), rot=(PI / 2, 0, 0), m=mat('#9A6B3F', 0.8, key='log'), vertices=10, radius=0.17, depth=12.5)
    rain = rain_streaks(c=V(-1, -4, 2))
    def anim(t):
        flow(t, 1.5, 0.1 * t / 3.8); rain(t)
        p.pose(pos=p0(), yaw=0.3, worry=1, wide=0.5, mouth=0.4, armL=(-2.7, -0.4, 0, -1.6), armR=(-2.7, 0.4, 0, -1.6), look=(0, 0.6))
        u = sm(t / 3.8); cam.location = V(0.6, -1.6, 4.6).lerp(V(-0.4, -2.8, 4.4), u); tgt.location = V(-2.0, -6.8, gz(*P0) + 1.2)
    return anim

def B4():
    rnd, aA, aB = world('rain')
    for c in aA + aB: grow(c, 1.0)
    p = Person(KHASI); cam, tgt = make_cam(28)
    pm = bpy.data.materials.new('rotwood'); pm.use_nodes = True; pb = pm.node_tree.nodes['Principled BSDF']; pb.inputs['Roughness'].default_value = 0.9
    planks = [prim('cube', (0, -5.6 + i * 0.5, DECK + 0.15), scale=(1.4, 0.42, 0.08), m=pm, size=1) for i in range(23)]
    logs = [prim('cylinder', (x, 0, DECK - 0.05), rot=(PI / 2, 0, 0), m=pm, vertices=10, radius=0.17, depth=12.5) for x in (-0.45, 0.45)]
    moss = [prim('ico_sphere', (rnd.uniform(-0.6, 0.6), -5 + i * 0.7, DECK + 0.2), scale=(0.25, 0.2, 0.05), m=mat('#3F6B2A', 0.9, key='mold'), subdivisions=1, radius=1) for i in range(15)]
    rain = rain_streaks(c=V(0, -2, 2))
    r = random.Random(9); drift = [(r.uniform(-0.6, 0.6), r.uniform(-0.3, 0.3)) for _ in planks]
    def anim(t):
        rot = sm(t / 1.6); c0 = lin('#B88A55'); c1 = lin('#3B3326')
        pb.inputs['Base Color'].default_value = (*[a + (b - a) * rot for a, b in zip(c0, c1)], 1)
        for i, m_ in enumerate(moss): m_.hide_render = rot < i / 15
        flood = sm((t - 1.7) / 1.2); flow(t, 1.0 + 2.5 * flood, 2.0 * flood); rain(t)
        away = max(0.0, t - 2.3)
        for i, pl in enumerate(planks):
            pl.location = V(away * (3.5 + drift[i][0] * 2), -5.6 + i * 0.5 + away * drift[i][1], DECK + 0.15 + 0.1 * math.sin(t * 5 + i) * flood)
            pl.rotation_euler = (0, 0, away * drift[i][0])
            for m_ in moss: pass
        for i, lg in enumerate(logs): lg.location = V((-0.45, 0.45)[i] + away * 3.0, 0, DECK - 0.05); lg.rotation_euler = (PI / 2, 0, away * 0.3 * (1 if i else -1))
        for i, m_ in enumerate(moss): m_.location.x = (m_.location.x % 1.2) - 0.6 + away * 3.5
        p.pose(pos=p0(), yaw=0.4, worry=1, wide=sm((t - 2.0) / 0.3), mouth=0.6 * sm((t - 2.0) / 0.3), armL=(-1.5, -0.5, 0, -0.3), armR=(-1.5, 0.5, 0, -0.3))
        if t < 1.7:
            u = sm(t / 1.7); cam.location = V(1.6, -4.0, 4.4).lerp(V(1.4, -3.4, 4.0), u); tgt.location = V(0, -1.5, 3.0)
        else:
            u = sm((t - 1.7) / 1.0); cam.location = V(1.4, -3.4, 4.0).lerp(V(-6.0, -1.5, 6.5), u); tgt.location = V(0, -1.5, 3.0).lerp(V(4.0, 0, 2.0), u)
    return anim

def B5():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    p = Person(KHASI); cam, tgt = make_cam(28)
    def anim(t):
        flow(t)
        p.pose(pos=p0(), yaw=0.0, turn=0.9 * math.sin(t * 2.4), look=(0.6 * math.sin(t * 2.4), 0.1), worry=0.5, armR=(-0.4, 0.2, 0.2, -2.2))
        u = sm(t / 2.7); cam.location = V(-5.0, -2.5, 4.2).lerp(V(0.5, -2.2, 4.2), u); tgt.location = V(-2.2, -6.8, gz(*P0) + 1.3)
    return anim

def B6():
    rnd, aA, aB = world('day')
    p = Person(KHASI); cam, tgt = make_cam(26)
    def anim(t):
        flow(t)
        for i, c in enumerate(aA + aB):
            grow(c, 1.0); c.rotation_euler = (0.02 * math.sin(t * 1.5 + i), 0, 0)
        look = sm((t - 1.0) / 0.6)
        p.pose(pos=p0(), yaw=1.03, wide=look, browup=look, mouth=0.4 * look, nod=-0.5 * look, look=(0.2, 0.8 * look))
        u = sm(t / 5.8)
        cam.location = V(-1.0, -1.8, 4.2).lerp(V(1.5, -0.5, 8.0), u); tgt.location = V(1.0, -8.5, 4.0).lerp(V(3.4, -10.2, 9.0), u)
    return anim

def B7():
    rnd, aA, aB = world('day')
    p = Person(KHASI); cam, tgt = make_cam(28)
    r = random.Random(5)
    wild = []
    for k in range(10):
        x0 = 3.4 + r.uniform(-2.5, 2.5); y0 = -10.2 + r.uniform(0.5, 4.5); top = gz(3.4, -10.2) + 7.8
        end = V(x0 + r.uniform(-2.5, 2.5), y0 + r.uniform(1, 5), WATER_Z - 0.3 if y0 > -6 else gz(x0, y0) - 0.2)
        wild.append(root_curve([V(x0, y0, top), V(x0 + r.uniform(-1, 1), y0 + r.uniform(0, 2), top - 3), end], 0.05))
    def anim(t):
        flow(t)
        for c in aA + aB: grow(c, 1.0)
        for i, c in enumerate(wild): grow(c, eo((t - 0.2 - i * 0.12) / 1.4))
        p.pose(pos=p0(), yaw=0.8, worry=1, mouth=0.3, armL=(-0.3, -0.9, 0, -1.8), armR=(-0.3, 0.9, 0, -1.8), look=(0.5, 0.3))
        u = sm(t / 3.4); cam.location = V(-3.5, -0.5, 4.6).lerp(V(-2.0, 0.8, 5.6), u); tgt.location = V(2.0, -7.5, 4.5)
    return anim

def B8():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    g = guides(); a, b = Person(KHASI), Person(KHASI2); cam, tgt = make_cam(28)
    def anim(t):
        flow(t)
        for i, e in enumerate(g):
            k = eo((t - 0.3 - i * 0.35) / 0.9); e.location = V((-0.55, -0.2, 0.2, 0.55, -1.15, 1.15)[i], -13 * (1 - k), 0)
        push = math.sin(t * 6)
        a.pose(pos=(-1.4, -7.4, gz(-1.4, -7.4)), yaw=PI, lean=0.5, crouch=0.2, armL=(-1.6 + 0.2 * push, -0.2, 0, -0.3), armR=(-1.6 + 0.2 * push, 0.2, 0, -0.3), worry=0.3)
        b.pose(pos=(0.9, -7.6, gz(0.9, -7.6)), yaw=PI, lean=0.5, crouch=0.2, armL=(-1.6 - 0.2 * push, -0.2, 0, -0.3), armR=(-1.6 - 0.2 * push, 0.2, 0, -0.3), smile=sm((t - 4) / 0.4))
        u = sm(t / 5.0); cam.location = V(7.5, -1.0, 6.5).lerp(V(6.0, 1.5, 5.5), u); tgt.location = V(0, -3.5, 2.8)
    return anim

def B9():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    g = guides(); br = Bridge(stones=False); cam, tgt = make_cam(28)
    sun = [o for o in bpy.data.objects if o.type == 'LIGHT'][0]
    bg = bpy.context.scene.world.node_tree.nodes['Background']
    def anim(t):
        flow(t, 3.0)
        k = sm(t / 3.3); br.set(grow_k=0.05 + 0.6 * k, thick=0.8, weave=0.0, stones=0.0)
        day = 0.5 + 0.5 * math.cos(t * 2 * PI * 1.6)   # días y noches pasando rápido
        sun.data.energy = 0.4 + 2.6 * day; bg.inputs['Strength'].default_value = 0.35 + 0.6 * day
        sun.rotation_euler = (math.radians(48), 0, math.radians(30 + t * 300))
        u = sm(t / 3.3); cam.location = V(6.5, -8.0, 6.2).lerp(V(6.0, -6.0, 6.0), u); tgt.location = V(0, -0.5, 2.6)
    return anim

def B10():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    g = guides(); br = Bridge(stones=False); a = Person(KHASI2); cam, tgt = make_cam(28)
    def anim(t):
        flow(t)
        reach = 0.65 + 0.35 * eo(t / 1.0)
        weave = sm((t - 1.6) / 3.4)
        br.set(grow_k=reach, thick=0.85, weave=weave, stones=0.0)
        fade = sm((t - 3.6) / 1.4)
        for e in g: e.location.z = -12 * fade
        tie = math.sin(t * 8) * (1 - sm((t - 2.4) / 0.4))
        a.pose(pos=(0.9, 7.1, gz(0.9, 7.1)), yaw=0.2, crouch=0.35, lean=0.4, armL=(-1.2 + 0.4 * tie, -0.2, 0, -0.8), armR=(-1.2 - 0.4 * tie, 0.2, 0, -0.8), smile=sm((t - 2.5) / 0.4))
        if t < 2.4:
            u = sm(t / 2.4); cam.location = V(3.8, 2.0, 5.2).lerp(V(3.4, 2.8, 5.0), u); tgt.location = V(0.4, 6.8, 3.4)
        else:
            u = sm((t - 2.4) / 3.0); cam.location = V(3.4, 2.8, 5.0).lerp(V(8.5, -2.0, 6.5), u); tgt.location = V(0.4, 6.8, 3.4).lerp(V(0, 0, 2.6), u)
    return anim

def B11():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    br = Bridge(); cam, tgt = make_cam(28)
    sparks = [prim('ico_sphere', (0, 0, 0), m=mat('#C8FF9A', 0.2, emit=3.0, key='spark'), subdivisions=2, radius=0.022) for _ in range(30)]
    r = random.Random(3); sp = [(r.uniform(-1.2, 1.2), r.uniform(-5, 5), r.uniform(0, 1)) for _ in sparks]
    def anim(t):
        flow(t)
        thick = 0.9 + 0.9 * sm((t - 1.6) / 4.2)
        br.set(grow_k=1.0, thick=thick, weave=1.0, stones=sm((t - 2.0) / 3.0))
        root_glow(0.15 * (0.5 + 0.5 * math.sin(t * 5)) * sm(t / 0.4) * (1 - sm((t - 4.6) / 1.2)))
        for (o, (x, y, ph)) in zip(sparks, sp):
            o.location = V(x, y, deck_z(y) + 0.2 + ((t * 0.6 + ph) % 1.0) * 1.4); o.hide_render = t > 5.2
        if t < 2.0:
            u = sm(t / 2.0); cam.location = V(2.6, -3.0, 4.0).lerp(V(2.3, -2.2, 3.9), u); tgt.location = V(0, 0.5, 2.6)
        else:
            u = sm((t - 2.0) / 4.2); cam.location = V(2.3, -2.2, 3.9).lerp(V(10, 1.0, 6.5), u); tgt.location = V(0, 0.5, 2.6).lerp(V(0, 0, 2.4), u)
    return anim

def B12():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    br = Bridge(); br.set(1.0, 1.8, 1.0, 1.0); cam, tgt = make_cam(28)
    people = crowd(8, rnd)
    def anim(t):
        flow(t)
        for i, p in enumerate(people):
            d = 1 if i % 2 == 0 else -1
            y = ((i * 1.7 + t * 1.2) % 15) - 7.5
            y = y * d
            on_deck(p, y, (-0.25 if d > 0 else 0.25), t + i * 0.3, yaw=PI if d > 0 else 0.0, smile=1, squint=0.3)
        u = sm(t / 4.9); cam.location = V(9.5, -5.0, 4.6).lerp(V(8.5, 3.0, 4.4), u); tgt.location = V(0, 0, 2.5)
    return anim

def B13():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    low = Bridge(); low.set(1.0, 1.7, 1.0, 1.0)
    up = Bridge(z0=DECK + 3.6, x0=0.0, rnd=random.Random(5)); up.set(1.0, 1.5, 1.0, 1.0)
    for sd in (-1, 1):   # raíces verticales que unen los dos pisos
        for y in (-4.5, -2.0, 0.5, 3.0):
            root_curve([V(sd * 1.15, y, deck_z(y) + 1.1), V(sd * 1.2, y + 0.2, deck_z(y) + 2.4), V(sd * 1.15, y + 0.3, deck_z(y + 0.3, DECK + 3.6))], 0.06)
    people = crowd(4, rnd); cam, tgt = make_cam(26)
    def anim(t):
        flow(t)
        for i, p in enumerate(people):
            zoff = 3.6 if i % 2 else 0.0; y = -3 + i * 1.6 + t * 0.8
            p.pose(pos=(0, y, deck_z(y, DECK + zoff) + 0.07), yaw=PI, walk=t * 7, amp=0.9, smile=1)
        u = sm(t / 2.3); cam.location = V(8.0, -1.5, 3.6).lerp(V(9.0, -2.5, 7.8), u); tgt.location = V(0, 0.5, 3.4).lerp(V(0, 0, 4.8), u)
    return anim

def B14():
    rnd, aA, aB = world('day')
    for c in aA + aB: grow(c, 1.0)
    br = Bridge(); br.set(1.0, 1.8, 1.0, 1.0)
    people = crowd(4, rnd); cam, tgt = make_cam(28)
    def anim(t):
        flow(t)
        for i, p in enumerate(people):
            y = -4 + i * 2.6 + t * 0.4; on_deck(p, y, 0.0, t + i, yaw=PI, smile=1)
        u = sm(t / 5.9); cam.location = V(-22, -26, 16).lerp(V(-30, 6, 22), u); tgt.location = V(0, 2, 3)
    return anim

def B15():
    rnd, aA, aB = world('dusk')
    for c in aA + aB: grow(c, 1.0)
    br = Bridge(); br.set(1.0, 1.8, 1.0, 1.0)
    a, k = Person(KHASI), Person(KID); cam, tgt = make_cam(28)
    for x in (-1.6, 1.6): SA.plight((x, 0, 4.2), power=40, hexc='#FFC27A', radius=1.0)
    def anim(t):
        flow(t)
        wave = math.sin(t * 7)
        a.pose(pos=(-0.25, -1.0, deck_z(-1.0) + 0.07), yaw=0.7, smile=1, squint=0.4, armR=(-2.8, 0.3 + 0.3 * wave, 0, -0.3))
        k.pose(pos=(0.3, 0.2, deck_z(0.2) + 0.07), yaw=0.9, smile=1, wide=0.4, armL=(-2.8, -0.3 - 0.3 * wave, 0, -0.3))
        an = -0.9 + t * 0.12
        cam.location = V(math.cos(an) * 13, math.sin(an) * 13, 5.0 + t * 0.3); tgt.location = V(0, -0.4, 3.2)
    return anim

# ------------------------------------------------------------------ render
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib3d.MATS.clear(); lib3d.OUTLINE = None; ROOTM.clear(); WATER.clear()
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
