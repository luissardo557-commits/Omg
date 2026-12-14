# "El faro sobre rieles" (Cape Hatteras, 1999) — explicativo con humor, cambio de lugar en cada frase.
# Uso: blender -b -P faro.py -- <toma> <carpeta_salida> [ancho] [frame_ini] [frame_fin]
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sahara'))
import bpy, bmesh, math, random
from mathutils import Vector
import lib3d
from lib3d import *
from people import Person, outlined

argv = sys.argv[sys.argv.index('--') + 1:]
SHOT = argv[0]; OUT = argv[1]
RESX = int(argv[2]) if len(argv) > 2 else 540
FSTART = int(argv[3]) if len(argv) > 3 else 0
FEND = int(argv[4]) if len(argv) > 4 else 10 ** 6
PI = math.pi; FPS = 24
SHOTS = {'F0': 6.78, 'F1': 2.96, 'F2': 3.52, 'F3': 2.26, 'F4': 2.54, 'F5': 2.96, 'F6': 2.14, 'F7': 3.02, 'F8': 2.0, 'F9': 2.94,
         'F10': 1.68, 'F11': 4.46, 'F12': 4.0, 'F13': 2.86, 'F14': 1.34, 'F15': 5.66, 'F16': 4.54, 'F17': 2.4, 'F18': 2.7,
         'F19': 3.0, 'F20': 4.74, 'F21': 3.98, 'F22': 4.26,
         'N1': 4.5, 'N2': 3.0, 'N3': 5.8, 'N4': 3.3}
WORKER = dict(shirt='#F07A1A', pants='#2F4A7A', hat='hard', collar='#FFD23F')
WORKER2 = dict(shirt='#2E86DE', pants='#33333B', hat='hard', collar='#FFD23F')
GUY = dict(shirt='#E84A5F', pants='#2B2B33')
FRIEND = dict(shirt='#8E44AD', pants='#2B2B33', glasses=True)
LAND = dict(shirt='#4A4A4A', pants='#2B2B33', mustache=True)
SAND_Z = 0.0

def plight(loc, power=100, hexc='#FFC27A', radius=0.3):
    d = bpy.data.lights.new('p', 'POINT'); d.energy = power; d.color = lin(hexc); d.shadow_soft_size = radius
    o = link(bpy.data.objects.new('p', d)); o.location = loc; return o

def speed_settings():
    e = bpy.context.scene.eevee; e.taa_render_samples = 8; e.use_soft_shadows = False; e.shadow_cascade_size = '1024'

# ------------------------------------------------------------------ materiales
def sand_mat():
    if 'sandb' in MATS: return MATS['sandb']
    m = bpy.data.materials.new('sandb'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.95
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.08
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*lin('#E9CF98'), 1); ramp.color_ramp.elements[1].color = (*lin('#F6E2B4'), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 1.2; wv.inputs['Distortion'].default_value = 2
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.05
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    MATS['sandb'] = m; return m

def spiral_mat():
    """Rayas en espiral blanco y negro del faro de Cape Hatteras."""
    if 'spiral' in MATS: return MATS['spiral']
    m = bpy.data.materials.new('spiral'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.55
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    at = nt.nodes.new('ShaderNodeMath'); at.operation = 'ARCTAN2'
    nt.links.new(sep.outputs['Y'], at.inputs[0]); nt.links.new(sep.outputs['X'], at.inputs[1])
    a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; a2.inputs[1].default_value = 2.0; nt.links.new(at.outputs[0], a2.inputs[0])
    zk = nt.nodes.new('ShaderNodeMath'); zk.operation = 'MULTIPLY'; zk.inputs[1].default_value = 0.42; nt.links.new(sep.outputs['Z'], zk.inputs[0])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(a2.outputs[0], ad.inputs[0]); nt.links.new(zk.outputs[0], ad.inputs[1])
    sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'; nt.links.new(ad.outputs[0], sn.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.0; nt.links.new(sn.outputs[0], gt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs['Color1'].default_value = (*lin('#1C1C1E'), 1); mx.inputs['Color2'].default_value = (*lin('#F7F7F2'), 1)
    nt.links.new(gt.outputs[0], mx.inputs['Fac']); nt.links.new(mx.outputs['Color'], b.inputs['Base Color'])
    MATS['spiral'] = m; return m

OCEAN = {}
def ocean(shore_y=12.0, col='#1F8FC4'):
    m = bpy.data.materials.new('sea'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = 0.1
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.4
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    root = empty((0, shore_y, 0))
    sea = prim('cube', (0, 200, -0.6), scale=(800, 400, 1.2), m=m, parent=root, size=1)
    foam = prim('cube', (0, 0.4, 0.06), scale=(800, 1.2, 0.08), m=mat('#FFFFFF', 0.5, key='foam'), parent=root, size=1)
    wet = prim('cube', (0, -1.6, 0.005), scale=(800, 3.0, 0.02), m=mat('#C9AE78', 0.6, key='wet'), parent=root, size=1)
    waves = [prim('cube', (0, 0, 0), scale=(70, 0.9, 0.06), m=mat('#E8F7FC', 0.5, key='wave'), size=1) for _ in range(4)]
    OCEAN.update(root=root, map=mp, foam=foam, waves=waves)
    return root

def sea_set(t, shore_y, splash=0.0):
    OCEAN['root'].location.y = shore_y
    OCEAN['map'].inputs['Location'].default_value[1] = t * 0.4
    OCEAN['foam'].scale.y = 1.2 + 0.6 * math.sin(t * 2.5)
    for i, w in enumerate(OCEAN['waves']):
        u = ((t * 0.35 + i / 4) % 1.0)
        w.location = (0, shore_y + 22 - u * 21, 0.02 + 0.08 * math.sin(u * PI) + splash * 0.25 * math.sin(u * PI)); w.scale.y = 0.4 + 0.8 * math.sin(u * PI)

def sand(size=600):
    bm = bmesh.new(); n = 120; step = size / n; vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = -size / 2 + i * step; y = -size / 2 + j * step
            h = (0.6 * math.sin(0.08 * x) * math.sin(0.06 * y) + 1.6 * sm((-y - 60) / 60) * (0.6 + 0.4 * math.sin(0.05 * x))) * (1 if y < 0 else max(0, 1 - y / 10))
            row.append(bm.verts.new((x, y, h)))
        vs.append(row)
    for j in range(n):
        for i in range(n): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new('sand'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new('sand', me)); me.materials.append(sand_mat()); return o

# ------------------------------------------------------------------ faro
class Lighthouse:
    H = 26.0
    def __init__(s, loc=(0, 0, 0)):
        s.root = empty(loc); s.body = empty((0, 0, 0), s.root)
        BR = mat('#A9442F', 0.85, key='brick'); BL = mat('#151517', 0.4, key='lhblack')
        s.base = prim('cylinder', (0, 0, 1.3), m=BR, parent=s.body, vertices=8, radius=4.3, depth=2.6)
        prim('cylinder', (0, 0, 2.65), m=mat('#E8E2D4', 0.7, key='stone'), parent=s.body, vertices=8, radius=4.45, depth=0.25)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=3.2, radius2=2.05, depth=20.5)
        me = bpy.data.meshes.new('tower'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        tw = link(bpy.data.objects.new('tower', me)); tw.parent = s.body; tw.location = (0, 0, 2.75 + 10.25); me.materials.append(spiral_mat())
        s.tower = tw
        for k in range(6):   # ventanitas
            z = 5 + k * 3.0; r = 3.2 - (z - 2.75) / 20.5 * 1.15
            prim('cube', (0, -r + 0.02, z), rot=(0.056, 0, 0), scale=(0.5, 0.12, 0.85), m=mat('#2A2A30', 0.3, key='lhwin'), parent=s.body, size=1)
        prim('cylinder', (0, 0, 23.4), m=BL, parent=s.body, vertices=24, radius=2.9, depth=0.35)
        for k in range(20):
            a = k / 20 * 2 * PI; prim('cylinder', (math.cos(a) * 2.8, math.sin(a) * 2.8, 24.0), m=BL, parent=s.body, vertices=6, radius=0.05, depth=1.0)
        prim('torus', (0, 0, 24.5), m=BL, parent=s.body, major_radius=2.8, minor_radius=0.06, major_segments=24, minor_segments=6)
        s.lamp = prim('cylinder', (0, 0, 24.6), m=mat('#FFF4B8', 0.1, emit=3.0, key='lamp'), parent=s.body, vertices=12, radius=1.4, depth=2.2)
        prim('cone', (0, 0, 26.5), m=BL, parent=s.body, vertices=16, radius1=1.7, depth=1.6)
        prim('uv_sphere', (0, 0, 27.4), m=BL, parent=s.body, segments=10, ring_count=6, radius=0.3)
        s.grid = empty((0, 0, 0), s.root)
        ST = mat('#5E6670', 0.35, key='steel')
        for k in range(7):
            prim('cube', (-4.2 + k * 1.4, 0, -0.35), scale=(0.45, 11, 0.7), m=ST, parent=s.grid, size=1)
        for k in range(5):
            prim('cube', (0, -4 + k * 2, -0.95), scale=(10.5, 0.5, 0.5), m=ST, parent=s.grid, size=1)
        s.grid.hide_render = True
        for c in s.grid.children: c.hide_render = True
    def show_grid(s, on):
        for c in s.grid.children: c.hide_render = not on
    def set(s, y=None, lift=0.0, wobble=0.0, t=0.0):
        if y is not None: s.root.location.y = y
        s.body.location.z = lift; s.grid.location.z = lift
        s.body.rotation_euler = (0.01 * wobble * math.sin(t * 9), 0.01 * wobble * math.cos(t * 7), 0)

def rails(y0=6, y1=-120):
    ST = mat('#7A828C', 0.3, key='rail'); MAT = mat('#4A3A2A', 0.9, key='tmat')
    L = y0 - y1; cy = (y0 + y1) / 2
    for k in range(7): prim('cube', (-4.2 + k * 1.4, cy, 0.12), scale=(0.3, L, 0.24), m=ST, size=1)
    for k in range(int(L / 2.5)): prim('cube', (0, y0 - k * 2.5, 0.02), scale=(11, 1.4, 0.08), m=MAT, size=1)

def jacks(n_x=5, n_y=5, kind='lift'):
    out = []; Y = mat('#F5B400', 0.4, key='jacky'); C = mat('#D8DDE2', 0.15, key='chrome')
    for i in range(n_x):
        for j in range(n_y):
            e = empty((-3.6 + i * 1.8, -3.6 + j * 1.8, 0))
            prim('cylinder', (0, 0, 0.35), m=Y, parent=e, vertices=12, radius=0.28, depth=0.7)
            p = prim('cylinder', (0, 0, 0.75), m=C, parent=e, vertices=12, radius=0.14, depth=0.5)
            out.append((e, p))
    return out

def keeper_house(x, y, rot=0.0):
    e = empty((x, y, 0)); e.rotation_euler = (0, 0, rot)
    prim('cube', (0, 0, 1.8), scale=(7, 5, 3.6), m=mat('#F4F1E8', 0.8, key='khw'), parent=e, size=1)
    r = prim('cylinder', (0, 0, 4.4), rot=(0, PI / 2, 0), scale=(1.6, 3.2, 1), m=mat('#B23A2E', 0.7, key='khr'), parent=e, vertices=3, radius=1, depth=7.4)
    for k in range(3): prim('cube', (-2.2 + k * 2.2, -2.52, 2.0), scale=(0.9, 0.05, 1.2), m=mat('#2F5D8A', 0.3, key='khwin'), parent=e, size=1)
    prim('cube', (0, -3.6, 0.9), scale=(7.4, 2.2, 0.15), m=mat('#B8B2A2', 0.8, key='porch'), parent=e, size=1)
    return e

def dune_grass(rnd, n=160, area=((-60, 60), (-50, -8))):
    G = [mat('#9DB04A', 0.8, key='g1'), mat('#7E9A3A', 0.8, key='g2'), mat('#C2B860', 0.8, key='g3')]
    for k in range(n):
        x = rnd.uniform(*area[0]); y = rnd.uniform(*area[1])
        if abs(x) < 9 and y > -40: continue
        for j in range(4):
            prim('cone', (x + rnd.uniform(-.4, .4), y + rnd.uniform(-.4, .4), 0.4), rot=(rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), 0), m=rnd.choice(G), vertices=4, radius1=0.08, depth=rnd.uniform(0.7, 1.3))

def fence(x0, x1, y):
    W = mat('#C9B68E', 0.8, key='fence')
    for k in range(int((x1 - x0) / 0.6)): prim('cube', (x0 + k * 0.6, y, 0.5), scale=(0.12, 0.06, 1.0), m=W, size=1)
    prim('cube', ((x0 + x1) / 2, y, 0.7), scale=(x1 - x0, 0.05, 0.1), m=W, size=1)

def clouds(rnd, n=9):
    for k in range(n):
        e = empty((rnd.uniform(-160, 160), rnd.uniform(60, 260), rnd.uniform(45, 80)))
        for j in range(4):
            prim('ico_sphere', (j * 4 - 6, rnd.uniform(-1, 1), rnd.uniform(-1, 1)), scale=(1.4, 1, 0.7), m=mat('#FFFFFF', 0.9, emit=0.35, key='cloud'), parent=e, subdivisions=2, radius=rnd.uniform(3, 5))

def beach(shore_y=12.0, mode='day', houses=True, seed=4):
    if mode == 'day': setup(world='#3FA0E8', strength=1.0, sun_rot=(50, 0, 40), sun_power=3.2, resx=RESX)
    elif mode == 'dusk': setup(world='#F2A65A', strength=0.85, sun_rot=(78, 0, -50), sun_power=2.6, resx=RESX)
    speed_settings(); rnd = random.Random(seed)
    sand(); ocean(shore_y); clouds(rnd)
    if mode == 'dusk': [o for o in bpy.data.objects if o.type == 'LIGHT'][0].data.color = (1.0, 0.72, 0.45)
    if houses:
        keeper_house(-16, -12, 0.0); keeper_house(16, -16, 0.2)
    dune_grass(rnd); fence(-40, -12, -24); fence(12, 40, -28)
    return rnd

def crowd(n, fits=(WORKER, WORKER2)):
    return [Person(fits[i % len(fits)]) for i in range(n)]

def ground(p, x, y, **kw): p.pose(pos=(x, y, 0.0), **kw)
def hide(p): p.root.location = V(0, -900, -50)

# ------------------------------------------------------------------ TOMAS
def F0(loop=False):
    """Gancho: el faro rueda sobre rieles empujado por obreros (y vuelve aquí al final: bucle)."""
    rnd = beach(shore_y=40)
    lh = Lighthouse(); lh.show_grid(True); rails()
    js = jacks()
    for e, p in js: e.location.z = -0.4
    ws = crowd(4)
    puffs = [prim('ico_sphere', (0, 0, 0), m=mat('#FFFFFF', 0.9, emit=0.4, key='puff'), subdivisions=2, radius=1) for _ in range(6)]
    cam, tgt = make_cam(24)
    def anim(t):
        y = -2.0 - 0.9 * t; lh.set(y=y, lift=1.3, t=t, wobble=0.3)
        for e, p in js: e.location = V(e.location.x % 9 - 3.6 if False else e.location.x, -3.6 + (js.index((e, p)) % 5) * 1.8 + y, 0.25)
        for i, w in enumerate(ws):
            x = -3.0 + i * 2.0; ground(w, x, y + 6.2, yaw=0.0, lean=0.6, crouch=0.25, walk=t * 6 + i, amp=0.6, armL=(-1.5, -0.1, 0, -0.2), armR=(-1.5, 0.1, 0, -0.2), worry=0.4, mouth=0.4)
        toot = sm((t - 3.6) / 0.3)
        for i, pf in enumerate(puffs):
            u = ((t - 3.6) * 0.9 + i / 6) % 1.0
            pf.location = V(0.3 * math.sin(i), y + 0.5 + u * 3, 28.2 + u * 6); s = (0.6 + 1.4 * u) * toot; pf.scale = (max(s, 0.001),) * 3; pf.hide_render = t < 3.6
        if t < 3.4:
            u = sm(t / 3.4); cam.location = V(7.5, y + 11.5, 2.2).lerp(V(9.5, y + 13.5, 4.5), u); tgt.location = V(0, y, 8.0).lerp(V(0, y, 12.0), u)
        else:
            u = sm((t - 3.4) / 3.0); cam.location = V(9.5, y + 13.5, 4.5).lerp(V(16, y + 22, 12), u); tgt.location = V(0, y, 12.0).lerp(V(0, y - 3, 13), u)
    return anim

def F1():
    rnd = beach(shore_y=14); lh = Lighthouse(); cam, tgt = make_cam(26)
    p = Person(GUY)
    def anim(t):
        sea_set(t, 14); lh.set(y=0)
        ground(p, 3.5, -7.0, yaw=0.5, smile=1, squint=0.3, armR=(-2.6, 0.4, 0, -0.2))
        u = sm(t / 3.0); cam.location = V(-40, -60, 45).lerp(V(-14, -26, 12), u); tgt.location = V(0, 4, 8).lerp(V(0, 0, 10), u)
    return anim

def F2():
    rnd = beach(shore_y=46); lh = Lighthouse(); cam, tgt = make_cam(26)
    M = mat('#FFD23F', 0.4, emit=1.0, key='dim'); arr = empty((0, 0, 0))
    bar = prim('cube', (0, 0, 0), scale=(0.25, 1, 0.25), m=M, parent=arr, size=1)
    tips = [prim('cone', (0, 0, 0), rot=(PI / 2 * sd, 0, 0), m=M, parent=arr, vertices=12, radius1=0.7, depth=1.4) for sd in (1, -1)]
    def anim(t):
        sea_set(t, 46); lh.set(y=0)
        g = eo((t - 0.6) / 0.8); L = 41 * g + 0.01
        bar.location = (6, 4.5 + L / 2, 1.0); bar.scale = (0.25, L, 0.25)
        tips[0].location = (6, 4.5 + L, 1.0); tips[1].location = (6, 4.5, 1.0); tips[0].rotation_euler = (-PI / 2, 0, 0); tips[1].rotation_euler = (PI / 2, 0, 0)
        for o in [bar] + tips: o.hide_render = t < 0.6
        u = sm(t / 3.5); cam.location = V(40, -26, 24).lerp(V(37, -22, 21), u); tgt.location = V(5, 18, 5)
    return anim

def F3():
    rnd = beach(shore_y=40); lh = Lighthouse(); cam, tgt = make_cam(26)
    sun = [o for o in bpy.data.objects if o.type == 'LIGHT'][0]
    def anim(t):
        sh = 40 - 28 * sm(t / 2.1); sea_set(t * 4, sh); lh.set(y=0)
        sun.rotation_euler = (math.radians(50), 0, math.radians(40 + t * 400))
        u = sm(t / 2.3); cam.location = V(38, -24, 20).lerp(V(35, -20, 17), u); tgt.location = V(4, 14, 6)
    return anim

def F4():
    """Chiste: el sueldo se encoge después de pagar la renta (calle de departamentos)."""
    setup(world='#8FD3FF', strength=1.0, sun_rot=(50, 0, 30), sun_power=3.0, resx=RESX); speed_settings()
    prim('cube', (0, 0, -0.05), scale=(80, 80, 0.1), m=mat('#B9B4AA', 0.9, key='sidewalk'), size=1)
    for k, col in enumerate(['#F28C8C', '#8CC9F2', '#F2D98C', '#9EE09E']):
        prim('cube', (-12 + k * 8, 6, 6), scale=(7.8, 6, 12), m=mat(col, 0.8), size=1)
        for r in range(3):
            for c in range(2): prim('cube', (-14 + k * 8 + c * 3.5, 2.98, 3 + r * 3.5), scale=(1.4, 0.05, 1.8), m=mat('#2F5D8A', 0.3, key='aptwin'), size=1)
    prim('cube', (0, 2.96, 1.3), scale=(1.6, 0.06, 2.6), m=mat('#6B3E26', 0.8, key='aptdoor'), size=1)
    g, l = Person(GUY), Person(LAND)
    wallet = prim('cube', (0, 0, 0), scale=(0.5, 0.12, 0.36), m=mat('#5A3A22', 0.7, key='wallet'), size=1)
    bills = [prim('cube', (0, 0, 0), scale=(0.45, 0.02, 0.22), m=mat('#58B368', 0.6, key='bill'), size=1) for _ in range(10)]
    r = random.Random(2); bv = [(r.uniform(-0.4, 0.4), r.uniform(0.2, 0.6), r.uniform(0, 0.4)) for _ in bills]
    cam, tgt = make_cam(30)
    def anim(t):
        ground(g, -1.0, 0.0, yaw=1.2, armL=(-1.2, -0.2, 0, -0.6), worry=sm((t - 1.2) / 0.3), wide=sm((t - 1.2) / 0.3), mouth=0.5 * sm((t - 1.2) / 0.3), look=(0.6, 0))
        ground(l, 1.0, 0.3, yaw=-1.2, smile=1, squint=0.5, armR=(-1.3, 0.3, 0, -0.3))
        hp = g.hand_pos('L'); shrink = 1 - 0.75 * sm((t - 0.9) / 1.0)
        wallet.location = hp + V(0.1, -0.1, 0); wallet.scale = (0.5 * shrink, 0.12 * shrink, 0.36 * shrink)
        for i, b in enumerate(bills):
            u = max(0.0, min(1.0, (t - 0.2 - bv[i][2]) / 1.0))
            b.location = hp.lerp(l.hand_pos('R'), u) + V(bv[i][0], 0, math.sin(u * PI) * (0.8 + bv[i][1])); b.rotation_euler = (u * 6, u * 3, u * 4); b.hide_render = u >= 1 or t < 0.2
        u = sm(t / 2.5); cam.location = V(1.5, -4.6, 1.7).lerp(V(0.8, -3.6, 1.6), u); tgt.location = V(0, 0.6, 1.3)
    return anim

def F5():
    rnd = beach(shore_y=9); lh = Lighthouse(); cam, tgt = make_cam(26); p = Person(GUY)
    M = mat('#FFD23F', 0.4, emit=1.0, key='dim')
    bar = prim('cube', (6, 6.5, 1.0), scale=(0.25, 4.6, 0.25), m=M, size=1)
    spray = [prim('ico_sphere', (0, 0, 0), m=mat('#FFFFFF', 0.5, key='spray'), subdivisions=1, radius=0.25) for _ in range(14)]
    r = random.Random(3); sp = [(r.uniform(-8, 8), r.uniform(0, 1), r.uniform(0.6, 1.4)) for _ in spray]
    def anim(t):
        sea_set(t * 1.5, 9, splash=1.0); lh.set(y=0)
        bar.scale.y = 4.6 * eo((t - 0.3) / 0.5) + 0.01
        for o, (x, ph, s) in zip(spray, sp):
            u = (t * 0.8 + ph) % 1.0; o.location = V(x, 9.3 - u, 0.2 + math.sin(u * PI) * 2.5 * s); o.scale = (s * (1 - u) + 0.01,) * 3
        ground(p, -11.0, -2.5, yaw=0.9, worry=1, wide=0.7, mouth=0.5, armL=(-0.4, -0.7, 0, -2.0), armR=(-0.4, 0.7, 0, -2.0), look=(0.5, 0))
        u = sm(t / 3.0); cam.location = V(-16, -6, 6).lerp(V(-13, -3, 5), u); tgt.location = V(0, 6, 4)
    return anim

def sandbags(n=18, y=6.0):
    B = mat('#C8B07A', 0.9, key='bag'); out = []
    for k in range(n):
        row = k // 6; x = -7 + (k % 6) * 2.6 + (1.3 if row % 2 else 0)
        o = prim('uv_sphere', (x, y, 0.35 + row * 0.6), scale=(1.25, 0.6, 0.35), m=B, segments=12, ring_count=8, radius=1); out.append((o, V(x, y, 0.35 + row * 0.6)))
    return out

def F6():
    rnd = beach(shore_y=9); lh = Lighthouse(); bags = sandbags(); ws = crowd(2); cam, tgt = make_cam(26)
    def anim(t):
        sea_set(t, 9); lh.set(y=0)
        for i, (o, p0) in enumerate(bags):
            k = eo((t - 0.1 - i * 0.07) / 0.3); o.location = p0 + V(0, 0, 4 * (1 - k)); o.hide_render = k <= 0
        ground(ws[0], -3, 3.8, yaw=0.0, crouch=0.3 + 0.2 * math.sin(t * 8), armL=(-1.2, -0.2, 0, -0.5), armR=(-1.2, 0.2, 0, -0.5), smile=1)
        ground(ws[1], 3, 3.8, yaw=0.0, crouch=0.3 + 0.2 * math.cos(t * 8), armL=(-1.2, -0.2, 0, -0.5), armR=(-1.2, 0.2, 0, -0.5), smile=1)
        u = sm(t / 2.1); cam.location = V(10, -5, 5).lerp(V(8.5, -3.5, 4.2), u); tgt.location = V(0, 5, 1.2)
    return anim

def F7():
    rnd = beach(shore_y=9); lh = Lighthouse(); bags = sandbags(); p = Person(WORKER); cam, tgt = make_cam(26)
    big = prim('cylinder', (0, 0, 0), rot=(0, PI / 2, 0), scale=(1.8, 1.8, 1), m=mat('#DDF2FA', 0.3, key='bigwave'), vertices=16, radius=1, depth=40)
    r = random.Random(5); fly = [(r.uniform(-2, 2), r.uniform(-6, -2), r.uniform(3, 8), r.uniform(-6, 6)) for _ in bags]
    def anim(t):
        sea_set(t, 9, splash=1.0); lh.set(y=0)
        wy = 20 - 15 * sm(t / 1.0); big.location = (0, wy, 0.8 + 1.5 * sm(t / 1.0)); big.hide_render = t > 1.6
        hit = max(0.0, t - 0.95)
        for (o, p0), (vx, vy, vz, sp) in zip(bags, fly):
            o.location = p0 + V(vx * hit, vy * hit, max(-p0.z + 0.3, vz * hit - 9 * hit * hit)); o.rotation_euler = (sp * hit, sp * hit * 0.7, 0)
        ground(p, 3.0, -1.5, yaw=0.3, worry=1, wide=sm((t - 1.0) / 0.2), mouth=0.8 * sm((t - 1.0) / 0.2), armL=(-2.5, -0.5, 0, -0.5), armR=(-2.5, 0.5, 0, -0.5))
        u = sm(t / 3.0); cam.location = V(11, -9, 5.5).lerp(V(9, -7, 4.5), u); tgt.location = V(0, 4, 1.8)
    return anim

def F8():
    rnd = beach(shore_y=9); lh = Lighthouse(); p = Person(GUY); cam, tgt = make_cam(30)
    bulb = prim('uv_sphere', (0, 0, 0), m=mat('#FFE45C', 0.2, emit=4.0, key='bulb'), segments=16, ring_count=10, radius=0.22)
    def anim(t):
        sea_set(t, 9); lh.set(y=0)
        ground(p, 4.5, -6.0, yaw=0.2, smile=sm((t - 0.6) / 0.3), browup=1, wide=0.5, armR=(-2.2, -0.6, -0.8, -0.2) if t > 0.6 else None, turn=-0.4)
        bulb.location = p.hand_pos('R').lerp(p.root.location + V(0, 0, 2.5), 0.0) * 0 + p.root.location + V(0, 0, 2.55); bulb.scale = (eo((t - 0.4) / 0.3) + 0.001,) * 3
        u = sm(t / 2.0); cam.location = V(5.5, -9.6, 1.8).lerp(V(5.2, -8.8, 1.8), u); tgt.location = V(3.0, -3.0, 2.6)
    return anim

def F9():
    rnd = beach(shore_y=9); lh = Lighthouse(); p = Person(GUY); cam, tgt = make_cam(26)
    BR = mat('#A9442F', 0.85, key='brick')
    bricks = [prim('cube', (0, 0, 0), scale=(0.5, 0.25, 0.22), m=BR, size=1) for _ in range(22)]
    r = random.Random(8); bd = [(r.uniform(-PI * 0.75, -PI * 0.25), r.uniform(0.4, 2.4), r.uniform(0, 0.6)) for _ in bricks]
    cracks = [prim('cube', (0, 0, 0), scale=(0.08, 0.06, 1.6), m=mat('#1A1A1A', 0.9, key='crack'), size=1) for _ in range(6)]
    for i, c in enumerate(cracks):
        a = -PI / 2 + (i - 2.5) * 0.25; c.location = (math.cos(a) * 3.2, math.sin(a) * 3.2, 3.5 + (i % 3) * 1.3); c.rotation_euler = (0, 0.5 * (1 if i % 2 else -1), a)
    def anim(t):
        sea_set(t, 9); lh.set(y=0, wobble=sm((t - 0.6) / 0.3) * 1.5, t=t)
        push = sm(t / 0.5)
        ground(p, 0.0, -4.9, yaw=PI, lean=0.6 * push, crouch=0.2, armL=(-1.6, -0.1, 0, -0.1), armR=(-1.6, 0.1, 0, -0.1),
               worry=sm((t - 0.9) / 0.2), wide=sm((t - 0.9) / 0.2), mouth=sm((t - 0.9) / 0.2))
        for c in cracks: c.hide_render = t < 0.8
        for b, (a, h, d) in zip(bricks, bd):
            u = max(0.0, t - 0.9 - d); b.location = V(math.cos(a) * (4.4 + u * 1.2), math.sin(a) * (4.4 + u * 1.2), max(0.12, h - 6 * u * u)); b.rotation_euler = (u * 5, u * 3, a)
            b.hide_render = t < 0.9 + d
        u = sm(t / 2.9); cam.location = V(4.5, -11.5, 3.0).lerp(V(3.5, -10, 3.4), u); tgt.location = V(0, -2, 3.0)
    return anim

def F10():
    """Chiste: galleta en el café (cocina)."""
    setup(world='#FFE6C7', strength=1.0, sun_rot=(40, 0, 30), sun_power=3.0, resx=RESX); speed_settings()
    prim('cube', (0, 0, -0.1), scale=(30, 30, 0.2), m=mat('#C08A5A', 0.6, key='table'), size=1)
    prim('cube', (0, 10, 6), scale=(30, 0.4, 14), m=mat('#F7EBD7', 0.8, key='kwall'), size=1)
    mug = prim('cylinder', (0, 0, 1.4), m=mat('#E8584F', 0.4, key='mug'), vertices=32, radius=1.6, depth=2.8)
    prim('torus', (1.75, 0, 1.5), rot=(PI / 2, 0, 0), m=mat('#E8584F', 0.4, key='mug'), major_radius=0.6, minor_radius=0.16)
    prim('cylinder', (0, 0, 2.72), m=mat('#5A3218', 0.15, key='coffee'), vertices=32, radius=1.45, depth=0.1)
    ck = empty((0, 0, 0)); half = empty((0, 0, 0), ck)
    CK = mat('#D9A15B', 0.8, key='cookie'); CH = mat('#3A2212', 0.6, key='chip')
    prim('cylinder', (0, 0, 0), rot=(PI / 2, 0, 0), m=CK, parent=ck, vertices=24, radius=1.1, depth=0.22)
    prim('cylinder', (0, 0, 0), rot=(PI / 2, 0, 0), scale=(1, 1, 1), m=CK, parent=half, vertices=24, radius=0.6, depth=0.23)
    for k in range(7): prim('uv_sphere', (math.cos(k) * 0.7, -0.12, math.sin(k * 1.3) * 0.7), m=CH, parent=ck, segments=8, ring_count=6, radius=0.11)
    drops = [prim('uv_sphere', (0, 0, 0), m=mat('#5A3218', 0.15, key='coffee'), segments=8, ring_count=6, radius=0.12) for _ in range(10)]
    cam, tgt = make_cam(30)
    def anim(t):
        dip = sm(t / 0.5) * (1 - sm((t - 0.7) / 0.3))
        ck.location = V(0.2, 0, 4.2 - 1.8 * dip); ck.rotation_euler = (0, 0.3, 0)
        fall = max(0.0, t - 0.9); half.location = V(0, 0, -0.75 - 3.5 * fall * fall); half.hide_render = False
        for i, d in enumerate(drops):
            a = i / 10 * 2 * PI; u = max(0.0, t - 1.0 - (i % 3) * 0.05)
            d.location = V(math.cos(a) * (0.6 + u * 1.5), math.sin(a) * (0.6 + u * 1.5), 2.8 + u * 3 - 9 * u * u); d.hide_render = t < 1.0 or d.location.z < 2.7
        cam.location = V(0.0, -6.5, 4.0); tgt.location = V(0, 0, 3.0)
    return anim

def cut_view():
    """Corte del terreno bajo el faro: base cortada y parrilla de acero."""
    rnd = beach(shore_y=12, houses=False); lh = Lighthouse(); lh.show_grid(True)
    return rnd, lh

def F11():
    rnd, lh = cut_view(); cam, tgt = make_cam(26); p = Person(WORKER)
    sparks = [prim('ico_sphere', (0, 0, 0), m=mat('#FFB43C', 0.2, emit=6.0, key='spk'), subdivisions=1, radius=0.06) for _ in range(20)]
    beams = list(lh.grid.children)
    def anim(t):
        sea_set(t, 12); lh.set(y=0, lift=0.0)
        for i, b in enumerate(beams):
            k = eo((t - 1.2 - i * 0.18) / 0.6)
            if b.scale.x < 1.0:   # vigas largas (en Y)
                b.location.y = -14 * (1 - k)
            else:
                b.location.x = 14 * (1 - k)
            b.hide_render = t < 1.2 + i * 0.18
        for i, s in enumerate(sparks):
            u = (t * 2 + i / 20) % 1.0; s.location = V(-2 + u * 2.5, -4.4 - u * 0.8, 0.3 + math.sin(u * 4 + i) * 0.4); s.hide_render = t > 1.4
        ground(p, -2.6, -5.4, yaw=0.3, crouch=0.4, lean=0.3, armL=(-1.3, -0.2, 0, -0.3), armR=(-1.3, 0.2, 0, -0.3))
        u = sm(t / 4.4); cam.location = V(9, -13, 3.2).lerp(V(12, -10, 4.5), u); tgt.location = V(0, -1, 1.5)
    return anim

def F12():
    rnd, lh = cut_view(); js = jacks(); cam, tgt = make_cam(26)
    ws = crowd(2)
    def anim(t):
        sea_set(t, 12)
        lift = 1.4 * sm((t - 0.6) / 2.6); lh.set(y=0, lift=lift)
        for e, pst in js: e.location.z = -0.3; pst.scale.z = 1 + lift * 2.2; pst.location.z = 0.75 + lift * 0.55
        ground(ws[0], -7, -6, yaw=-0.6, smile=1, armR=(-2.5, 0.4, 0, -0.2))
        ground(ws[1], 7, -6.5, yaw=0.6, wide=0.6, browup=1)
        u = sm(t / 4.0); cam.location = V(14, -16, 4).lerp(V(17, -19, 7), u); tgt.location = V(0, 0, 4).lerp(V(0, 0, 8), u)
    return anim

def F13():
    rnd, lh = cut_view(); js = jacks(); cam, tgt = make_cam(30)
    lights = [prim('uv_sphere', (0, 0, 0), m=mat('#3CFF6A', 0.2, emit=4.0, key='led'), segments=8, ring_count=6, radius=0.09) for _ in js]
    op = Person(WORKER2); laptop = prim('cube', (0, 0, 0), scale=(0.5, 0.35, 0.03), m=mat('#2A2A2E', 0.3, key='laptop'), size=1)
    def anim(t):
        sea_set(t, 12); lift = 1.4 + 0.15 * math.sin(t * 3); lh.set(y=0, lift=lift)
        for (e, pst), l in zip(js, lights):
            e.location.z = -0.3; pst.scale.z = 1 + lift * 2.2; pst.location.z = 0.75 + lift * 0.55
            l.location = e.location + V(0.3, -0.25, 0.5); l.hide_render = int(t * 4) % 2 == 1
        ground(op, -1.5, -7.2, yaw=PI * 0.9, crouch=0.15, armL=(-1.2, -0.2, 0, -1.2), armR=(-1.2, 0.2, 0, -1.2), smile=1, squint=0.4, look=(0, -0.5))
        laptop.location = op.hand_pos('L').lerp(op.hand_pos('R'), 0.5) + V(0, 0.15, 0.05)
        u = sm(t / 2.9); cam.location = V(4.5, -9.0, 1.4).lerp(V(2.5, -8.5, 1.2), u); tgt.location = V(0, -2.5, 0.8)
    return anim

def F14():
    rnd, lh = cut_view(); js = jacks(); p = Person(GUY); cam, tgt = make_cam(28)
    def anim(t):
        sea_set(t, 12); lh.set(y=0, lift=1.4)
        for e, pst in js: e.location.z = -0.3; pst.scale.z = 1 + 1.4 * 2.2; pst.location.z = 0.75 + 1.4 * 0.55
        ground(p, 2.5, -8.5, yaw=0.3, worry=0.6, armR=(-2.6, 0.2, 0.3, -2.0), look=(-0.4, 0.5), nod=-0.3)
        cam.location = V(4.8, -12.5, 2.2) + V(0, 0.3 * t, 0); tgt.location = V(1.0, -5, 3.5)
    return anim

def moving_scene(shore=12, mode='day'):
    rnd = beach(shore_y=shore, mode=mode); lh = Lighthouse(); lh.show_grid(True); rails()
    rollers = [prim('cylinder', (0, 0, 0), rot=(0, PI / 2, 0), m=mat('#C9CED4', 0.2, key='roller'), vertices=10, radius=0.16, depth=0.5) for _ in range(28)]
    pushers = []
    for x in (-2.8, 2.8):
        e = empty((x, 0, 0.5)); prim('cylinder', (0, 0, 0), rot=(PI / 2, 0, 0), m=mat('#F5B400', 0.4, key='jacky'), parent=e, vertices=12, radius=0.3, depth=1.6)
        pst = prim('cylinder', (0, -1.2, 0), rot=(PI / 2, 0, 0), m=mat('#D8DDE2', 0.15, key='chrome'), parent=e, vertices=12, radius=0.15, depth=1.0)
        pushers.append((e, pst))
    def set_y(y, t, stroke=0.0):
        lh.set(y=y, lift=1.3)
        for i, r in enumerate(rollers):
            r.location = V(-4.2 + (i % 7) * 1.4, y - 3 + (i // 7) * 2.0, 0.4); r.rotation_euler = (0, PI / 2, 0); r.rotation_euler.x = -y * 3
        for e, pst in pushers: e.location.y = y + 6.4 + 1.2 * stroke; pst.location.y = -1.2 - 1.2 * stroke; pst.scale.z = 1 + 2.4 * stroke
    return rnd, lh, set_y

def F15():
    rnd, lh, set_y = moving_scene(); cam, tgt = make_cam(26); ws = crowd(2)
    def anim(t):
        sea_set(t, 12)
        steps = min(5, int(t / 1.1)); ph = (t % 1.1) / 1.1
        y = -1.5 * (steps + sm(ph / 0.6)); stroke = 1 - sm(ph / 0.6) if ph < 0.6 else sm((ph - 0.6) / 0.4)
        set_y(y, t, stroke)
        ground(ws[0], -6.5, y + 2, yaw=-0.9, smile=1, armR=(-2.4, 0.3, 0, -0.2))
        ground(ws[1], 6.5, y + 4, yaw=0.9, smile=1, squint=0.4)
        u = sm(t / 5.6); cam.location = V(16, 2, 5).lerp(V(15, -6, 6), u); tgt.location = V(0, -2, 3).lerp(V(0, -6, 4), u)
    return anim

def F16():
    rnd, lh, set_y = moving_scene(); cam, tgt = make_cam(30); w = Person(WORKER)
    soap = prim('cube', (0, 0, 0), scale=(0.35, 0.2, 0.15), m=mat('#FF8FC8', 0.3, key='soap'), size=1)
    bubs = [prim('uv_sphere', (0, 0, 0), m=mat('#E8F8FF', 0.05, alpha=0.5, key='bub'), segments=12, ring_count=8, radius=0.12) for _ in range(18)]
    r = random.Random(6); bb = [(r.uniform(-0.6, 0.6), r.uniform(0, 1), r.uniform(0.6, 1.4)) for _ in bubs]
    def anim(t):
        sea_set(t, 12); set_y(0, t)
        rub = math.sin(t * 9)
        ground(w, -1.4, -9.5 + 0.0, yaw=PI / 2, crouch=0.75, lean=0.6, armR=(-1.1 + 0.15 * rub, 0.1, 0, -0.4), armL=(-0.6, -0.3, 0, -0.5), smile=1, squint=0.5)
        hp = w.hand_pos('R'); soap.location = V(-0.0 + 0.4 * rub, -9.5, 0.32); soap.rotation_euler = (0, 0, 0.3 * rub)
        for o, (x, ph, s) in zip(bubs, bb):
            u = (t * 0.5 + ph) % 1.0; o.location = V(x + 0.2 * math.sin(u * 9), -9.5 + x * 0.5, 0.4 + u * 2.2); o.scale = (s * (0.4 + u),) * 3
        u = sm(t / 4.5); cam.location = V(1.8, -12.2, 1.1).lerp(V(1.4, -11.6, 0.9), u); tgt.location = V(-0.2, -9.5, 0.5)
    return anim

def snail():
    e = empty(); S = mat('#C98A4B', 0.5, key='shell'); B = mat('#B8C47A', 0.6, key='slug')
    prim('uv_sphere', (0, 0, 0.18), scale=(1.6, 0.6, 0.35), m=B, parent=e, segments=16, ring_count=8, radius=0.3)
    prim('torus', (-0.05, 0, 0.55), rot=(PI / 2, 0, 0), m=S, parent=e, major_radius=0.25, minor_radius=0.15, major_segments=18, minor_segments=8)
    for sd in (1, -1): prim('cylinder', (0.42, sd * 0.08, 0.45), rot=(0, 0.4, 0), m=B, parent=e, vertices=6, radius=0.025, depth=0.35)
    e.scale = (1.5, 1.5, 1.5); return e

def F17():
    rnd, lh, set_y = moving_scene(); cam, tgt = make_cam(28); sn = snail()
    def anim(t):
        sea_set(t, 12); set_y(-0.12 * t, t)
        sn.location = V(6.2, -1.5 - 1.6 * t, 0.0); sn.rotation_euler = (0, 0, -PI / 2)
        u = sm(t / 2.4); cam.location = V(9.5, -9, 1.6).lerp(V(9.0, -10, 1.8), u); tgt.location = V(4.5, -3, 2.0)
    return anim

def F18():
    rnd, lh, set_y = moving_scene(); cam, tgt = make_cam(26); ws = crowd(3)
    dust = [prim('ico_sphere', (0, 0, 0), m=mat('#EAD7A8', 0.9, alpha=0.7, key='dust'), subdivisions=1, radius=0.5) for _ in range(16)]
    def anim(t):
        sea_set(t, 12); y = -10 * t; set_y(y, t, 0.5 + 0.5 * math.sin(t * 12))
        for i, d in enumerate(dust):
            u = (t * 1.5 + i / 16) % 1.0; d.location = V(-5 + (i % 8) * 1.4, y + 5 + u * 6, 0.4 + u); d.scale = (0.5 + u,) * 3
        for i, w in enumerate(ws):
            ground(w, -7 + i * 0.8, y + 1 - i * 1.4, yaw=PI, walk=t * 14 + i, amp=1.0, worry=0.5, wide=0.8, mouth=0.6)
        cam.location = V(13, y - 4, 4.5); tgt.location = V(0, y, 5)
    return anim

def F19():
    rnd, lh, set_y = moving_scene(mode='dusk'); cam, tgt = make_cam(26); ws = crowd(5, (WORKER, WORKER2, GUY))
    conf = [prim('cube', (0, 0, 0), scale=(0.15, 0.02, 0.1), m=mat(c, 0.5), size=1) for c in ['#FF4D6D', '#FFD23F', '#3BCEAC', '#4D96FF'] * 6]
    r = random.Random(1); cv = [(r.uniform(-8, 8), r.uniform(-8, 4), r.uniform(0, 1)) for _ in conf]
    Y = -60
    def anim(t):
        sea_set(t, 12); arrive = eo(t / 0.8); set_y(Y + 6 * (1 - arrive), t)
        for i, w in enumerate(ws):
            jump = max(0.0, math.sin(t * 7 + i)) * 0.4 * sm((t - 0.8) / 0.2)
            w.pose(pos=(-6 + i * 3, Y - 8, jump), yaw=PI * (0.9 + 0.05 * i), smile=1, squint=0.5, armL=(-2.8, -0.3, 0, 0), armR=(-2.8, 0.3, 0, 0))
        for o, (x, y, ph) in zip(conf, cv):
            u = ((t - 0.9) * 0.4 + ph) % 1.0; o.location = V(x, Y + y, 9 - u * 9); o.rotation_euler = (t * 5 + ph * 9, t * 3, 0); o.hide_render = t < 0.9
        u = sm(t / 3.0); cam.location = V(10, Y - 22, 5).lerp(V(14, Y - 26, 9), u); tgt.location = V(0, Y, 9)
    return anim

def F20():
    rnd = beach(shore_y=60, mode='dusk'); lh = Lighthouse(); cam, tgt = make_cam(26)
    beam = prim('cone', (0, 0, 0), rot=(0, PI / 2, 0), m=mat('#FFF4B8', 0.1, emit=2.0, alpha=0.25, key='beam'), vertices=16, radius1=0.6, radius2=5, depth=40)
    def anim(t):
        sea_set(t, 60); lh.set(y=0)
        a = t * 1.2; beam.location = V(math.cos(a) * 21, math.sin(a) * 21, 24.6); beam.rotation_euler = (0, PI / 2, a)
        an = -1.9 + t * 0.16; cam.location = V(math.cos(an) * 42, math.sin(an) * 42, 9 + t * 0.6); tgt.location = V(0, 0, 13)
    return anim

def F21():
    """Chiste: el amigo que tarda más que el faro."""
    rnd, lh, set_y = moving_scene(); cam, tgt = make_cam(28)
    a, b = Person(GUY), Person(FRIEND)
    car = empty((-9, -14, 0))
    prim('cube', (0, 0, 0.8), scale=(2.0, 4.2, 1.0), m=mat('#2E86DE', 0.3, key='car'), parent=car, size=1)
    prim('cube', (0, -0.3, 1.6), scale=(1.8, 2.2, 0.8), m=mat('#2E86DE', 0.3, key='car'), parent=car, size=1)
    for x in (-1, 1):
        for y in (-1.4, 1.4): prim('cylinder', (x, y, 0.4), rot=(0, PI / 2, 0), m=mat('#1A1A1A', 0.6, key='tire'), parent=car, vertices=12, radius=0.4, depth=0.3)
    def anim(t):
        sea_set(t, 12); set_y(-4 - 2.0 * t, t)
        tap = math.sin(t * 10)
        ground(a, -7.2, -13.0, yaw=-0.9, worry=0.8, squint=0.6, armL=(-1.4, -0.3, 0.6, -1.6), armR=(-1.2 + 0.2 * tap, 0.3, -0.4, -1.4), look=(0.6, 0))
        ground(b, 7.0, -2.0 - 0.4 * t, yaw=PI * 0.9, walk=t * 1.5, amp=0.25, smile=1, squint=0.6, look=(0, -0.3))
        u = sm(t / 4.0); cam.location = V(-10.5, -22, 3).lerp(V(-8, -21, 3.5), u); tgt.location = V(0, -8, 3).lerp(V(0, -10, 4), u)
    return anim

def F22():
    """El mar vuelve a acercarse… y regresa al plano del inicio (bucle)."""
    a0 = F0()
    sun = None
    def anim(t):
        # primeros 2.4 s: el mar avanza hacia el faro en su lugar nuevo; luego se funde con el plano del gancho
        a0(max(0.0, t - 2.6) * 0.0)
        sh = 40 - 30 * sm(t / 2.4); sea_set(t, sh)
        cam = bpy.context.scene.camera; tgt = cam.constraints[0].target
        if t < 2.6:
            u = sm(t / 2.6); cam.location = V(30, 20, 14).lerp(V(14, 14, 6), u); tgt.location = V(0, 0, 8).lerp(V(0, 4, 8), u)
        # al final la cámara queda exactamente como en el primer fotograma del gancho
    return anim


# ------------------------------------------------------------------ tomas nuevas (guion v2)
def ship(parent=None, sunk=False, scale=1.0):
    e = empty((0, 0, 0), parent); W = mat('#5A3A22' if sunk else '#7A4E2C', 0.8, key='hull' + ('s' if sunk else ''))
    D = mat('#4A3B2E' if sunk else '#B08A5A', 0.8, key='deck' + ('s' if sunk else ''))
    prim('uv_sphere', (0, 0, 0), scale=(4.2, 1.3, 1.1), m=W, parent=e, smooth=True, segments=24, ring_count=12, radius=1)
    prim('cube', (0, 0, 0.55), scale=(7.6, 2.2, 0.12), m=D, parent=e, size=1)
    prim('cube', (-2.2, 0, 1.1), scale=(1.6, 1.4, 1.0), m=W, parent=e, size=1)
    for x, h, tilt in ((1.4, 6.0, 0.0), (-0.6, 5.0, 0.0)):
        if sunk: h *= 0.55; tilt = 0.5
        prim('cylinder', (x, 0, 0.6 + h / 2), rot=(tilt, 0, 0), m=W, parent=e, vertices=8, radius=0.12, depth=h)
        if not sunk: prim('cube', (x, 0, 0.9 + h * 0.6), scale=(0.08, 2.4, h * 0.55), m=mat('#EFE6D2', 0.9, key='sail'), parent=e, size=1)
    e.scale = (scale,) * 3; return e

def N1():
    """Bajo las olas: barcos hundidos (Cementerio del Atlántico)."""
    setup(world='#0B3550', strength=0.6, sun_rot=(10, 0, 30), sun_power=1.6, resx=RESX); speed_settings()
    sc = bpy.context.scene; wn = sc.world.node_tree.nodes; ramp = [n for n in wn if n.type == 'VALTORGB'][0]
    ramp.color_ramp.elements[0].color = (*lin('#03141F'), 1); ramp.color_ramp.elements[1].color = (*lin('#0E5A7E'), 1)
    prim('plane', (0, 0, 0), m=mat('#4F6B6A', 0.95, key='seabed'), size=400)
    r = random.Random(3)
    for k in range(40):
        prim('ico_sphere', (r.uniform(-40, 40), r.uniform(-10, 60), 0), scale=(r.uniform(0.6, 2), r.uniform(0.6, 2), r.uniform(0.3, 1)), m=mat('#3E5552', 0.9, key='rock'), subdivisions=1, radius=1)
    for (x, y, rz, rx) in ((0, 6, 0.4, 0.25), (-13, 22, -0.9, -0.3), (12, 30, 1.9, 0.2), (-4, 44, 0.2, 0.3), (18, 60, -0.5, 0.2)):
        sh = ship(sunk=True); sh.location = (x, y, 0.7); sh.rotation_euler = (rx, 0.25, rz)
    for k in range(6):
        b = prim('cone', (r.uniform(-20, 20), r.uniform(5, 50), 18), rot=(0, 0, 0), m=mat('#BFEFFF', 0.1, emit=0.5, alpha=0.06, key='ray'), vertices=16, radius1=4, radius2=0.6, depth=36)
        b.rotation_euler = (0.15, 0.1, 0)
    fish = [prim('cone', (0, 0, 0), rot=(0, PI / 2, 0), scale=(0.3, 0.6, 1), m=mat('#FFB43C', 0.4, key='fish'), vertices=8, radius1=0.4, depth=1.0) for _ in range(14)]
    fv = [(r.uniform(-12, 12), r.uniform(2, 30), r.uniform(1.5, 6), r.uniform(0, 6)) for _ in fish]
    bubs = [prim('uv_sphere', (0, 0, 0), m=mat('#E8F8FF', 0.05, alpha=0.4, key='bub'), segments=10, ring_count=6, radius=0.12) for _ in range(20)]
    bv = [(r.uniform(-3, 3), r.uniform(3, 9), r.uniform(0, 1)) for _ in bubs]
    cam, tgt = make_cam(24)
    def anim(t):
        for f, (x, y, z, ph) in zip(fish, fv): f.location = V(x + t * 2.2 + math.sin(ph) * 2, y, z + 0.3 * math.sin(t * 2 + ph))
        for b, (x, y, ph) in zip(bubs, bv):
            u = (t * 0.35 + ph) % 1.0; b.location = V(x, y, 1 + u * 14)
        u = sm(t / 4.5); cam.location = V(9, -10, 4).lerp(V(5, -6, 3), u); tgt.location = V(0, 12, 1.5).lerp(V(-2, 18, 1.5), u)
    return anim

def night_world(strength=0.35):
    setup(world='#10203A', strength=strength, sun_rot=(60, 0, -30), sun_power=0.35, resx=RESX); speed_settings()
    ramp = [n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'VALTORGB'][0]
    ramp.color_ramp.elements[0].color = (*lin('#22324A'), 1); ramp.color_ramp.elements[1].color = (*lin('#070C18'), 1)
    d = [o for o in bpy.data.objects if o.type == 'LIGHT'][0]; d.data.color = (0.6, 0.7, 1.0)
    return d

def beam_obj():
    return prim('cone', (0, 0, 0), m=mat('#FFF4B8', 0.1, emit=3.0, alpha=0.3, key='beam'), vertices=16, radius1=0.6, radius2=7, depth=60)

def N2():
    """Tormenta de noche: un barco lucha contra las olas; el haz del faro al fondo."""
    night_world(0.3); ocean(-200, '#0E3550')
    lh = Lighthouse((-22, 95, 0)); glow = plight((-22, 95, 25), 40000, '#FFE9A0', 2)
    sh = ship(); sh.location = (0, 20, 0)
    r = random.Random(4)
    rain = [prim('cube', (0, 0, 0), scale=(0.03, 0.03, 1.2), m=mat('#BFD6FF', 0.2, emit=0.6, alpha=0.5, key='rain'), size=1) for _ in range(90)]
    rv = [(r.uniform(-14, 14), r.uniform(4, 30), r.uniform(0, 1)) for _ in rain]
    flash = plight((0, 10, 40), 0, '#DDE8FF', 5)
    cam, tgt = make_cam(26)
    def anim(t):
        sea_set(t * 2, -20, splash=1.0)
        sh.location = V(0, 20, 0.4 + 1.2 * math.sin(t * 2.6)); sh.rotation_euler = (0.25 * math.sin(t * 2.0), 0.18 * math.sin(t * 1.4 + 1), 0.3)
        for o, (x, y, ph) in zip(rain, rv):
            u = (t * 2.2 + ph) % 1.0; o.location = V(x + 2 * u, y, 14 - u * 16); o.rotation_euler = (0, 0.15, 0)
        flash.data.energy = 40000 if (1.1 < t < 1.18 or 1.26 < t < 1.32) else 0
        u = sm(t / 3.0); cam.location = V(10, 2, 3.0).lerp(V(8.5, 5, 2.6), u) + shake(t, 1.1, 0.4, 0.15); tgt.location = V(-2, 20, 2.5)
    return anim

def N3():
    """1935: el mar llega al faro, lo apagan y lo abandonan."""
    night_world(0.4); sand(); ocean(5, '#123E5A')
    lh = Lighthouse(); lamp = MATS['lamp'].node_tree.nodes['Principled BSDF']; glow = plight((0, 0, 24.6), 3000, '#FFE9A0', 1.5)
    k = Person(dict(shirt='#1B2C4A', pants='#2B2B33', hat='navy', mustache=True))
    bag = prim('cube', (0, 0, 0), scale=(0.4, 0.18, 0.3), m=mat('#6B4A2B', 0.7, key='bag2'), size=1)
    cam, tgt = make_cam(26)
    def anim(t):
        sea_set(t * 1.3, 5, splash=0.8); lh.set(y=0)
        off = sm((t - 2.6) / 0.25); flick = 0.0 if t < 2.0 or t > 2.6 else (0.7 if int(t * 14) % 3 == 0 else 0)
        e = 3.0 * (1 - off) * (1 - flick)
        lamp.inputs['Emission Strength'].default_value = e * 2; glow.data.energy = 3000 * e / 3
        wk = max(0.0, t - 3.0)
        ground(k, 2.0 - wk * 0.3, -6.5 - wk * 1.4, yaw=PI + 0.2, walk=wk * 7, amp=0.7 if wk > 0 else 0, nod=0.35, worry=0.6, armR=(-0.2, 0.1, 0, -0.2))
        bag.location = k.hand_pos('R') + V(0, 0, -0.15)
        u = sm(t / 5.8); cam.location = V(14, -22, 4).lerp(V(17, -26, 6), u); tgt.location = V(0, -2, 12).lerp(V(0, -4, 10), u)
    return anim

def sign(text, parent, z=2.6, col='#FFFFFF'):
    e = empty((0, 0, z), parent)
    prim('cube', (0, 0, -0.9), scale=(0.05, 0.05, 1.8), m=mat('#8A6A44', 0.8, key='stick'), parent=e, size=1)
    prim('cube', (0, 0, 0), scale=(1.45, 0.06, 0.55), m=mat(col, 0.8), parent=e, size=1)
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = text; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 0.2; cu.extrude = 0.005
    o = link(bpy.data.objects.new('t', cu)); o.parent = e; o.location = (0, -0.05, 0); o.rotation_euler = (PI / 2, 0, 0)
    o.data.materials.append(mat('#C0201A', 0.6, key='signtxt'))
    return e

def N4():
    """Juicio: vecinos contra mover el faro; el juez golpea el mazo."""
    setup(world='#E8D9C0', strength=0.8, sun_rot=(40, 0, 20), sun_power=2.6, resx=RESX); speed_settings()
    WD = mat('#7A4E2C', 0.6, key='wood'); DK = mat('#4A2E1A', 0.6, key='wooddk')
    prim('cube', (0, 0, -0.05), scale=(40, 40, 0.1), m=mat('#B98A5A', 0.7, key='floor'), size=1)
    prim('cube', (0, 7, 5), scale=(40, 0.3, 10), m=mat('#E9DCC4', 0.9, key='cwall'), size=1)
    for x in (-6, 6): prim('cylinder', (x, 6.6, 5), m=mat('#F4EEE2', 0.6, key='col'), vertices=16, radius=0.5, depth=10)
    prim('cube', (0, 4.5, 1.1), scale=(6, 1.4, 2.2), m=WD, size=1)
    prim('cube', (0, 4.5, 2.25), scale=(6.3, 1.6, 0.12), m=DK, size=1)
    j = Person(dict(shirt='#111114', pants='#111114', glasses=True))
    gav = empty((0, 0, 0)); prim('cylinder', (0, 0, 0), rot=(0, PI / 2, 0), m=DK, parent=gav, vertices=12, radius=0.12, depth=0.38)
    prim('cylinder', (0, 0, -0.3), m=DK, parent=gav, vertices=8, radius=0.03, depth=0.6)
    mini = Lighthouse((1.8, 4.3, 2.32)); mini.root.scale = (0.045,) * 3
    fits = [dict(shirt='#E84A5F', pants='#2B2B33'), dict(shirt='#3BA55C', pants='#33333B', hat='straw'), dict(shirt='#F0A030', pants='#2B2B33', mustache=True), dict(shirt='#4D96FF', pants='#2B2B33', hat='bun')]
    ppl = [Person(f) for f in fits]; texts = ['¡NO LO TOQUEN!', '¡SE VA A CAER!', '¡DÉJENLO!', '¡NO!']
    signs = [sign(tx, p.root, col=c) for tx, p, c in zip(texts, ppl, ['#FFFFFF', '#FFE45C', '#FFFFFF', '#FFE45C'])]
    cam, tgt = make_cam(28)
    def anim(t):
        bang = abs(math.sin(t * 4.2)) if t > 0.6 else 0
        j.pose(pos=(0, 5.6, 0.9), yaw=0.0, armR=(-1.4 + 0.8 * bang, 0.2, 0, -0.9), worry=0.8, squint=0.5, mouth=0.3)
        gav.location = j.hand_pos('R') + V(0, 0, 0.05)
        for i, p in enumerate(ppl):
            jump = max(0.0, math.sin(t * 6 + i * 1.3)) * 0.25
            ground(p, -2.4 + i * 1.6, 0.2 + (i % 2) * 0.6, yaw=0.0, worry=1, mouth=0.6 + 0.3 * math.sin(t * 9 + i), armL=(-2.6 + 0.3 * math.sin(t * 6 + i), -0.2, 0, -0.3), wide=0.4)
            p.root.location.z = jump; signs[i].location = (0.3, 0, 2.0 + 0.1 * math.sin(t * 6 + i))
        u = sm(t / 3.3); cam.location = V(1.2, -9.0, 2.8).lerp(V(0.6, -7.8, 2.6), u); tgt.location = V(0, 2.5, 2.0)
    return anim

# ------------------------------------------------------------------ render
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib3d.MATS.clear(); lib3d.OUTLINE = None; OCEAN.clear()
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
