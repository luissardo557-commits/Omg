# Montaje de "El faro sobre rieles": acción absurda desde el fotograma 0, corte cada ~1.9 s, subtítulo de una palabra,
# rótulos con números, música alegre (pentatónica mayor), efectos por escena y final en bucle con el primer plano.
# Uso: python3 compose_faro.py <carpeta_frames> <carpeta_scratch> <prefijo_voz: kok|mau> <salida.mp4>
import sys, os, json, subprocess, math
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps

FR, D, PRE, OUTP = sys.argv[1:5]
VOZ = os.path.join(D, PRE + '.wav')
W, H, FPS, SR = 1080, 1920, 24, 44100
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
cuts = json.load(open(os.path.join(D, PRE + '_cuts.json')))
END = cuts[-1][1]
S = {k: (a, cuts[i + 1][1]) for i, (k, a) in enumerate(cuts[:-1])}
RENDER = {k: round(b - a + 0.3, 2) for k, (a, b) in S.items()}
words = json.load(open(os.path.join(D, PRE + '_words.json')))
KEY = {'FARO', 'TONELADAS', 'MILLA', 'RIELES', 'TRENECITO', 'PLAYA', 'CAROLINA', 'NORTE', 'MAR', 'PIES', 'ENCOGE', 'SUELDO',
       'RENTA', 'AGUA', 'FÁCIL', 'COSTALES', 'ARENA', 'OLAS', 'CARTÓN', 'MOVERLO', 'LADRILLO', 'DESMORONA', 'GALLETA', 'CAFÉ',
       'CORTAS', 'PARRILLA', 'VIGAS', 'ACERO', '100', 'GATOS', 'HIDRÁULICOS', 'UNIFICADO', 'RODILLOS', '5', 'JABÓN', 'LITERAL',
       'HERMANO', '10', 'TRESCIENTOS', 'CINCUENTA', '23', 'DÍAS', 'CAPE', 'HATTERAS', 'ESTADOS', 'UNIDOS', 'ETIQUETA', 'AMIGO',
       'OTRA', 'VEZ', 'SETENTA', 'QUINIENTOS', 'VEINTE', 'ALTO'}
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def clean(w): return w.strip('¡!¿?,.:;…').upper()
def wstart(txt, after=0.0, before=1e9):
    return next(w[0] for w in words if after <= w[0] < before and clean(w[2]) == txt.upper())
def ws(txt, k):
    try: return wstart(txt, *S[k])
    except StopIteration: return S[k][0]

# ------------------------------------------------------------------ plan de planos
def n(k): return int(round((RENDER[k] - 0.3) * FPS))
FRAMES = [(1.0, 0.5, 0.5), (1.3, 0.5, 0.56), (1.14, 0.42, 0.5), (1.22, 0.58, 0.45), (1.0, 0.5, 0.5), (1.32, 0.5, 0.62)]
LIMIT = {'F10': (1.1, 0.5, 0.5), 'F14': (1.1, 0.5, 0.5), 'F20': (1.12, 0.5, 0.5)}
TARGET = 1.9; fi = 0; CLIPS = []
for i, (k, a) in enumerate(cuts[:-1]):
    b = cuts[i + 1][1]
    m = max(1, round((b - a) / TARGET)); bounds = [a]
    for j in range(1, m):
        x = a + (b - a) * j / m
        cand = [w[0] for w in words if a + 0.9 < w[0] < b - 0.9]
        if cand: x = min(cand, key=lambda c: abs(c - x))
        if x - bounds[-1] > 0.8: bounds.append(x)
    bounds.append(b)
    for t0, t1 in zip(bounds[:-1], bounds[1:]):
        z, cx, cy = FRAMES[fi % len(FRAMES)]; fi += 1
        if k in LIMIT and z > LIMIT[k][0]: z, cx, cy = LIMIT[k]
        if k == 'F0' and t0 == 0: z, cx, cy = 1.0, 0.5, 0.5
        CLIPS.append((t0, t1, k, z, cx, cy, 'scene' if t0 == a and t0 > 0 else None))
print(len(CLIPS), 'planos; corte medio', round(END / len(CLIPS), 2), 's')

# ------------------------------------------------------------------ audio
N = int(END * SR); t = np.arange(N) / SR; rng = np.random.default_rng(7)
def lp(x, a):
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)
def add(buf, at, sig, amp=1.0):
    i = int(at * SR); j = min(N, i + len(sig))
    if 0 <= i < N: buf[i:j] += amp * sig[:j - i]
def env(a, b, f=0.3): return np.clip((t - a) / f, 0, 1) * np.clip((b - t) / f, 0, 1)
def tone(f, d, dec=6, kind='pluck'):
    nn = int(d * SR); tt = np.arange(nn) / SR; ph = 2 * np.pi * f * tt
    s = np.sin(ph) + (0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph) if kind == 'pluck' else 0)
    return s * np.minimum(1, tt / 0.005) * np.exp(-tt * dec)
def noise(d, a=0.3, dec=8):
    nn = int(d * SR); tt = np.arange(nn) / SR
    return lp(rng.standard_normal(nn), a) * np.exp(-tt * dec)
def whoosh(d=0.5):
    nn = int(d * SR); tt = np.arange(nn) / SR
    return lp(rng.standard_normal(nn), 0.12) * np.sin(np.pi * tt / d) ** 2
def riser(d):
    nn = int(d * SR); tt = np.arange(nn) / SR
    return lp(rng.standard_normal(nn), 0.15) * (tt / d) ** 2 + 0.3 * np.sin(2 * np.pi * (200 + 600 * (tt / d) ** 2) * tt) * (tt / d) ** 2
def tom(f=90, d=0.35):
    nn = int(d * SR); tt = np.arange(nn) / SR
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 30))) * np.exp(-tt * 9)
def whistle(d=0.9):   # silbato de tren (acorde)
    nn = int(d * SR); tt = np.arange(nn) / SR; e = np.minimum(1, tt / 0.05) * np.minimum(1, (d - tt) / 0.15)
    return sum(np.sin(2 * np.pi * f * tt) for f in (523, 659, 784)) / 3 * e * (1 + 0.1 * np.sin(2 * np.pi * 6 * tt))
def gull():
    nn = int(0.35 * SR); tt = np.arange(nn) / SR
    return np.sin(2 * np.pi * (1500 - 700 * tt / 0.35) * tt) * np.sin(np.pi * tt / 0.35) ** 2
def hiss(d): nn = int(d * SR); tt = np.arange(nn) / SR; return (rng.standard_normal(nn) - lp(rng.standard_normal(nn), 0.3)) * np.minimum(1, tt / 0.05) * np.exp(-tt * 2)
def note(m): return 440 * 2 ** ((m - 69) / 12)
def at(k, frac): a, b = S[k]; return a + (b - a) * frac
mus = np.zeros(N); sfx = np.zeros(N)
T_PAY = ws('jabón', 'F16')
scale = [60, 62, 64, 67, 69, 72, 74, 76]          # pentatónica mayor (sabor costa / country alegre)
beat = 60 / 124
pat = [0, 2, 4, 2, 5, 4, 2, 1, 0, 2, 4, 6, 5, 4, 3, 2]
for k, x in enumerate(np.arange(0.0, END - 1.0, beat / 2)):
    if T_PAY - 0.9 < x < T_PAY: continue                      # silencio tenso antes de "jabón"
    add(mus, x, tone(note(scale[pat[k % 16]]), 0.3, 10), 0.08)
    if k % 4 == 0: add(mus, x, tone(note([48, 48, 53, 55][(k // 8) % 4]), 0.5, 5), 0.17)
    if k % 4 == 2: add(mus, x, tom(120, 0.2), 0.12)
    if k % 2 == 1: add(mus, x, noise(0.04, 0.8, 60), 0.05)
# ambiente de playa: olas que suben y bajan + gaviotas
sea = lp(rng.standard_normal(N), 0.04) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 5.5)); sfx += 0.22 * sea
for x in np.arange(1.0, END, 4.3): add(sfx, x + rng.uniform(0, 1), gull(), 0.05)
add(sfx, 0.0, tom(55, 0.6), 0.6)                                                          # golpe inicial
add(sfx, ws('trenecito', 'F0') - 0.05, whistle(1.0), 0.35)                                # chu-chú
for x in np.arange(0.2, S['F1'][0], 0.42): add(sfx, x, noise(0.08, 0.5, 30), 0.12)        # traqueteo
for c in CLIPS[1:]: add(sfx, c[0] - 0.12, whoosh(0.28), 0.55 if c[6] else 0.22)
add(sfx, at('F3', 0.0), riser(1.8), 0.25)                                                 # time-lapse
add(sfx, ws('renta', 'F4'), tone(note(55), 0.5, 4, 'sine'), 0.3); add(sfx, ws('renta', 'F4') + 0.25, tone(note(50), 0.9, 3, 'sine'), 0.3)  # "womp womp"
add(sfx, at('F5', 0.1), noise(1.5, 0.08, 1.8), 1.2)                                       # ola
for j in range(10): add(sfx, at('F6', 0.05) + j * 0.07, tom(90, 0.15), 0.25)             # costales
add(sfx, at('F7', 0.25), noise(1.8, 0.06, 1.4), 1.8); add(sfx, at('F7', 0.3), whoosh(1.0), 0.8)
add(sfx, at('F8', 0.3), tone(note(84), 0.5, 6, 'sine'), 0.15)                              # idea (ding)
for j in range(9): add(sfx, at('F9', 0.3) + j * 0.11 + rng.uniform(0, 0.05), noise(0.12, 0.35, 25), 0.5)  # ladrillos
for j in range(5): add(sfx, at('F10', 0.5) + j * 0.06, noise(0.08, 0.6, 30), 0.35)       # galleta
a, b = S['F11']; add(sfx, a + 0.05, (rng.standard_normal(int(1.4 * SR)) * np.sin(2 * np.pi * 900 * np.arange(int(1.4 * SR)) / SR) * 0.4), 0.25)  # sierra
for j in range(5): add(sfx, at('F11', 0.3) + j * 0.18, tom(70, 0.25), 0.35)              # vigas
add(sfx, at('F12', 0.12), hiss(2.5), 0.22); add(sfx, at('F12', 0.15), riser(2.0), 0.2)    # hidráulica
for x in np.arange(S['F13'][0], S['F13'][1], 0.25): add(sfx, x, tone(1800, 0.05, 60, 'sine'), 0.08)
add(sfx, at('F14', 0.1), tone(note(67), 0.25, 8), 0.15); add(sfx, at('F14', 0.4), tone(note(70), 0.4, 6), 0.15)
for j in range(5): add(sfx, at('F15', 0.05) + j * 1.1 * (S['F15'][1] - S['F15'][0]) / 5.36, tom(65, 0.4), 0.45); add(sfx, at('F15', 0.05) + j * 1.0, hiss(0.4), 0.08)
for j in range(10): add(sfx, T_PAY + j * 0.12 + rng.uniform(0, 0.05), tone(rng.uniform(900, 1500), 0.08, 30, 'sine'), 0.12)  # burbujas
add(sfx, T_PAY, tone(note(36), 0.8, 4, 'sine'), 0.5)
add(sfx, at('F17', 0.1), tone(note(43), 2.0, 1.2, 'sine'), 0.12)                          # caracol lento
a, b = S['F18']; sfx += 0.6 * lp(rng.standard_normal(N), 0.08) * env(a, b, 0.2)          # retumbe rápido
a, b = S['F19']; sfx += 0.5 * lp(rng.standard_normal(N), 0.4) * env(a + 0.6, b, 0.3)     # aplausos
for j in range(14): add(sfx, at('F19', 0.25) + rng.uniform(0, 1.5), noise(0.03, 0.9, 80), 0.4)
for j, m in enumerate([72, 76, 79, 84]): add(mus, S['F20'][0] + 0.15 + j * 0.13, tone(note(m), 0.9, 4), 0.12)
add(sfx, ws('etiqueta', 'F21'), tone(note(88), 0.3, 8, 'sine'), 0.15)
add(sfx, at('F22', 0.05), noise(2.0, 0.08, 1.2), 0.9); add(sfx, END - 1.4, riser(1.4), 0.35)
bed = mus + 0.6 * sfx; bed *= np.clip((END - t) / 0.15, 0, 1); bed = bed / np.max(np.abs(bed)) * 0.8
bedp = os.path.join(D, f'_bed_{PRE}.wav'); sf.write(bedp, np.stack([bed, np.roll(bed, 200)], 1).astype(np.float32), SR)
mix = os.path.join(D, f'_mix_{PRE}.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOZ, '-i', bedp, '-filter_complex',
                '[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=90,volume=1.8,apad,asplit=2[v][sc];'
                '[1:a]volume=0.55[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=300[md];'
                '[v][md]amix=inputs=2:duration=shortest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]',
                '-map', '[out]', '-ar', '44100', '-t', f'{END:.2f}', mix], check=True)

# ------------------------------------------------------------------ texto
def font(size, var=b'Black'):
    f = ImageFont.truetype(os.path.expanduser('~/.fonts/Montserrat.ttf'), size); f.set_variation_by_name(var); return f
FW = font(118); FT = font(84); FS = font(60, b'ExtraBold')
NUM = {'DIEZ': '10', 'CIEN': '100', 'CINCO': '5', 'VEINTITRÉS': '23'}
def word_img(w):
    c = clean(w); txt = NUM.get(c, w.strip(',.:;…').rstrip('.').upper())
    col = (255, 214, 64, 255) if c in KEY or NUM.get(c) in KEY else (255, 255, 255, 255)
    d = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    bb = d.textbbox((0, 0), txt, font=FW, stroke_width=10)
    im = Image.new('RGBA', (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.text((20 - bb[0] + 6, 20 - bb[1] + 8), txt, font=FW, fill=(0, 0, 0, 120), stroke_width=10, stroke_fill=(0, 0, 0, 120))
    dr.text((20 - bb[0], 20 - bb[1]), txt, font=FW, fill=col, stroke_width=10, stroke_fill=(0, 0, 0, 255))
    if im.width > W - 60:
        r = (W - 60) / im.width; im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    return im
WIMG = [(w[0], w[1], word_img(w[2])) for w in words]
for i in range(len(WIMG) - 1):
    a, b, im = WIMG[i]
    if WIMG[i + 1][0] - b < 0.35: WIMG[i] = (a, WIMG[i + 1][0], im)
def tag(img, text, x, y, f, alpha=1.0, col=(255, 255, 255)):
    if alpha <= 0: return
    sz = f.size
    while ImageDraw.Draw(img).textlength(text, font=f) + 16 > W - 90 and sz > 30:
        sz -= 4; f = font(sz)
    ImageDraw.Draw(img).text((x, y), text, font=f, fill=col + (int(255 * alpha),), stroke_width=8, stroke_fill=(0, 0, 0, int(255 * alpha)), anchor='mm')
Y, B, G, R = (255, 214, 64), (120, 210, 255), (140, 230, 120), (255, 120, 110)
# (escena, palabra que lo dispara, texto, y, tamaño, color)
LABELS = [('F0', 'toneladas', '4.800 TONELADAS', 360, 120, Y), ('F0', 'milla', '+½ MILLA SOBRE RIELES', 480, 72, (255, 255, 255)),
          ('F1', 'carolina', 'CAROLINA DEL NORTE', 360, 96, B), ('F2', 'setenta', '1870', 340, 150, Y), ('F2', 'pies', 'MAR A 1.500 PIES', 470, 80, B),
          ('F3', 'encoge', 'LA PLAYA SE ENCOGE', 360, 90, R), ('F4', 'sueldo', 'TU SUELDO', 360, 120, G), ('F5', 'pies', 'SOLO 120 PIES', 360, 120, R),
          ('F6', 'costales', 'COSTALES DE ARENA', 360, 90, Y), ('F7', 'cartón', '¡COMO CARTÓN!', 360, 110, R), ('F8', 'moverlo', 'PLAN: MOVERLO', 360, 100, Y),
          ('F9', 'ladrillo', 'DE LADRILLO', 360, 120, R), ('F11', 'vigas', 'VIGAS DE ACERO', 360, 110, B), ('F12', 'cien', '100 GATOS HIDRÁULICOS', 360, 90, Y),
          ('F13', 'sistema', 'SISTEMA DE GATOS', 340, 96, Y), ('F13', 'unificado', 'UNIFICADO', 450, 110, Y), ('F15', 'rodillos', '100 RODILLOS', 360, 110, B),
          ('F15', 'cinco', 'DE 5 EN 5 PIES', 470, 90, Y), ('F16', 'jabón', 'JABÓN', 360, 160, (255, 150, 210)), ('F17', 'diez', 'DÍA 1: 10 PIES', 360, 110, R),
          ('F18', 'trescientos', '355 PIES EN UN DÍA', 360, 96, G), ('F19', 'días', '23 DÍAS', 360, 150, Y), ('F19', 'pie', '¡DE PIE!', 480, 90, (255, 255, 255)),
          ('F20', 'cape', 'CAPE HATTERAS', 330, 110, Y), ('F20', 'alto', 'EL FARO DE LADRILLO MÁS ALTO DE EE. UU.', 440, 52, (255, 255, 255)),
          ('F21', 'etiqueta', '@ ESE AMIGO', 360, 120, Y), ('F22', 'otra', 'OTRA VEZ…', 360, 130, Y)]
LT = [(k, ws(w, k), txt, y, font(sz), col) for k, w, txt, y, sz, col in LABELS]

# ------------------------------------------------------------------ video
cache = {}
def frames(k):
    if k not in cache: cache[k] = sorted(os.path.join(FR, k, f) for f in os.listdir(os.path.join(FR, k)) if f.endswith('.jpg'))
    return cache[k]
def framed(path, z, cx, cy, sepia=0.0):
    src = Image.open(path).convert('RGB'); sw, sh = src.size
    if sepia > 0:
        sp = ImageOps.colorize(ImageOps.grayscale(src), (60, 40, 20), (245, 225, 185)); src = Image.blend(src, sp, sepia)
    cw, ch = sw / z, sh / z
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw); y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    return src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)).convert('RGBA')
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-i', mix, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUTP], stdin=subprocess.PIPE)
nf = int(END * FPS)
for f in range(nf):
    g = f / FPS
    c = next((c for c in CLIPS if c[0] <= g < c[1]), CLIPS[-1])
    t0, t1, k, z, cx, cy, fx = c
    fr = frames(k); a, b = S[k]; rel = (g - a) / (b - a); idx = max(0, min(len(fr) - 1, int(rel * n(k))))
    p = (g - t0) / 0.14
    if g == 0 or (k == 'F0' and t0 == 0): zz = z * (1 + 0.025 * (g - t0) / max(0.5, t1 - t0))   # fotograma 0 sin golpe: ya es la acción
    else: zz = z * (1 + 0.08 * (1 - sm(p))) if p < 1 else z * (1 + 0.025 * (g - t0) / max(0.5, t1 - t0))
    if k == 'F22' and g > END - 0.5: zz = 1.0                                                     # bucle: queda igual al fotograma 0
    img = framed(fr[idx], zz, cx, cy, sepia=0.85 if k == 'F2' else 0.0)
    for k2, ts, txt, y, f2, col in LT:
        if k2 == k and g > ts - 0.05: tag(img, txt, W / 2, y, f2, sm((g - ts + 0.05) / 0.2), col)
    if fx == 'scene' and p < 0.6:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(150 * max(0, 1 - p / 0.6)))))
    for a2, b2, im in WIMG:
        if a2 <= g < b2:
            age = g - a2; k3 = min(1.0, age / 0.08); s2 = 1.18 - 0.18 * k3
            im2 = im.resize((int(im.width * s2), int(im.height * s2)), Image.BILINEAR) if s2 != 1 else im
            img.alpha_composite(im2, (int((W - im2.width) / 2), int(880 - im2.height / 2)))
            break
    ff.stdin.write(img.convert('RGB').tobytes())
    if f % 240 == 0: print('frame', f, '/', nf, flush=True)
ff.stdin.close(); ff.wait(); print('ok', OUTP)
