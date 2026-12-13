# Montaje de "Puentes de raíces vivas" (misma fórmula que hielo v2): gancho de avances, corte cada ~1.9 s,
# subtítulo de una palabra, rótulos, música y efectos. Sirve para cualquiera de las dos voces.
# Uso: python3 compose_puentes.py <carpeta_frames> <carpeta_scratch> <prefijo_voz: mau|kok> <salida.mp4>
import sys, os, json, subprocess, math
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FR, D, PRE, OUTP = sys.argv[1:5]
VOZ = os.path.join(D, PRE + '.wav')
W, H, FPS, SR = 1080, 1920, 24, 44100
RENDER = {'B1': 3.66, 'B2': 3.5, 'B3': 3.82, 'B4': 4.16, 'B5': 2.68, 'B6': 5.8, 'B7': 3.36, 'B8': 5.02, 'B9': 3.32,
          'B10': 5.56, 'B11': 6.26, 'B12': 4.94, 'B13': 2.28, 'B14': 5.94, 'B15': 6.55}
cuts = json.load(open(os.path.join(D, PRE + '_cuts.json')))
END = cuts[-1][1]; HOOK = cuts[1][1]
S = {k: (a, cuts[i + 1][1]) for i, (k, a) in enumerate(cuts[:-1])}
words = json.load(open(os.path.join(D, PRE + '_words.json')))
KEY = {'PUENTE', 'FUERTE', 'AÑO', 'CEMENTO', 'CLAVOS', 'LLUVIOSOS', 'SECRETO', 'CRECIENDO', 'INDIA', 'RÍO', 'FÁCIL', 'MADERA',
       'ONCE', 'MIL', 'LLUVIA', 'PUDRE', 'CRECIDAS', 'AGUA', 'FICUS', 'ELÁSTICA', 'RAÍCES', 'PROBLEMA', 'PALMERA', 'GUÍAS',
       'DIEZ', 'QUINCE', 'AÑOS', 'ENTRELAZAN', 'FUNDEN', 'VIVO', 'ENGORDAN', 'DECENAS', 'CIEN', 'DOS', 'PISOS', 'VIVAS',
       'KHASI', 'MEGHALAYA', 'PACIENCIA', 'COMENTARIOS', 'SABES', 'SECRETO:'}
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def clean(w): return w.strip('¡!¿?,.:;…').upper()
def wstart(txt, after=0.0, before=1e9):
    return next(w[0] for w in words if after <= w[0] < before and clean(w[2]) == txt.upper())

# ------------------------------------------------------------------ plan de planos
def n(k): return int(round((RENDER[k] - 0.3) * FPS))
t_que = wstart('que', 0, HOOK); t_sin = wstart('sin', 0, HOOK); t_en = wstart('en', t_sin, HOOK); t_y = wstart('y', t_en, HOOK)
CLIPS = [  # (t0, t1, plano, f0, f1, zoom, cx, cy, efecto)
    (0.0, t_que, 'B12', 10, 110, 1.12, 0.5, 0.5, 'hook'),
    (t_que, t_sin, 'B11', 50, 145, 1.0, 0.5, 0.5, 'hook'),
    (t_sin, t_en, 'B10', 50, 125, 1.1, 0.5, 0.5, 'hook'),
    (t_en, t_y, 'B3', 10, 85, 1.05, 0.5, 0.5, 'hook'),
    (t_y, HOOK, 'B9', 0, 76, 1.0, 0.5, 0.5, 'mystery'),
]
FRAMES = [(1.0, 0.5, 0.5), (1.3, 0.5, 0.56), (1.14, 0.42, 0.5), (1.22, 0.58, 0.45), (1.0, 0.5, 0.5), (1.32, 0.5, 0.62)]
LIMIT = {'B9': (1.12, 0.5, 0.5), 'B13': (1.1, 0.5, 0.5), 'B14': (1.1, 0.5, 0.5)}
TARGET = 1.9; fi = 0
for i, (k, a) in enumerate(cuts[1:-1], 1):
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
        CLIPS.append((t0, t1, k, None, None, z, cx, cy, 'scene' if t0 == a else None))
print(len(CLIPS), 'planos; corte medio', round(END / len(CLIPS), 2), 's')

# ------------------------------------------------------------------ audio
N = int(END * SR); t = np.arange(N) / SR; rng = np.random.default_rng(5)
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
def note(m): return 440 * 2 ** ((m - 69) / 12)
mus = np.zeros(N); sfx = np.zeros(N)
scale = [62, 63, 66, 67, 69, 70, 73, 74]          # escala tipo Bhairav (sabor indio)
beat = 60 / 122
pat = [0, 2, 4, 2, 5, 4, 2, 1, 0, 2, 4, 6, 5, 4, 2, 3]
for k, x in enumerate(np.arange(0.0, END - 1.2, beat / 2)):
    if t_y - 0.1 < x < HOOK: continue
    add(mus, x, tone(note(scale[pat[k % 16]]), 0.35, 9), 0.085)
    if k % 4 == 0: add(mus, x, tone(note(scale[[0, 0, 3, 4][(k // 8) % 4]] - 24), 0.5, 5), 0.16)
    if k % 8 in (3, 6): add(mus, x, tom(110 if k % 8 == 3 else 80), 0.22)         # tabla/tom
    if k % 2 == 1 and x > HOOK: add(mus, x, noise(0.04, 0.8, 60), 0.05)
# ambiente: río y pájaros de selva
river = lp(rng.standard_normal(N), 0.05); sfx += 0.25 * river
for x in np.arange(0.5, END, 1.7):
    f0 = rng.uniform(2500, 4200)
    for j in range(int(rng.integers(2, 4))):
        nn = int(0.07 * SR); tt = np.arange(nn) / SR
        add(sfx, x + j * 0.11 + rng.uniform(0, 0.4), np.sin(2 * np.pi * (f0 + 900 * tt / 0.07) * tt) * np.sin(np.pi * tt / 0.07), 0.05)
# gancho
add(sfx, t_sin, tom(60, 0.5), 0.5)
sfx += 0.5 * lp(rng.standard_normal(N), 0.35) * env(t_en, t_y, 0.15)
add(sfx, t_y, tone(note(31), 1.6, 2, 'sine'), 0.7)
add(sfx, HOOK - 1.6, riser(1.6), 0.5)
add(sfx, HOOK, noise(0.5, 0.15, 7), 0.8); add(sfx, HOOK, tone(note(36), 0.8, 4, 'sine'), 0.5)
for c in CLIPS[1:]: add(sfx, c[0] - 0.12, whoosh(0.28), 0.55 if c[8] else 0.22)
def at(k, frac): a, b = S[k]; return a + (b - a) * frac
for j in range(6): add(sfx, at('B2', 0.2) + j * 0.12, noise(0.08, 0.5, 30), 0.6)                  # tablas que caen
for j in range(8): add(sfx, at('B2', 0.55) + j * 0.33, tom(160, 0.15), 0.2)                      # pasos
a, b = S['B3']; sfx += 0.9 * lp(rng.standard_normal(N), 0.5) * env(a, S['B4'][1], 0.3)          # lluvia
add(sfx, a + 0.05, noise(2.2, 0.03, 1.2), 2.5)                                                     # trueno
add(sfx, at('B4', 0.45), noise(1.6, 0.06, 1.5), 1.6); add(sfx, at('B4', 0.55), whoosh(1.0), 0.8)   # crecida
for j in range(5): add(sfx, at('B4', 0.6) + j * 0.2, tone(rng.uniform(180, 260), 0.25, 12), 0.2)  # crujidos
for j in range(4): add(sfx, at('B6', 0.1) + j * 0.15, tone(note(76 + 3 * j), 0.7, 4, 'sine'), 0.1)
for j in range(10): add(sfx, at('B7', 0.05) + j * 0.12, noise(0.15, 0.2, 20), 0.25)                # ramas
for j in range(6): add(sfx, at('B8', 0.1) + j * 0.35, tom(70, 0.3), 0.45)                          # troncos
a, b = S['B9']
for x in np.arange(a, b, 0.13): add(sfx, x, tone(2400, 0.04, 80, 'sine'), 0.12)                   # reloj acelerado
add(sfx, b - 1.4, riser(1.4), 0.35)
for j in range(6): add(sfx, at('B10', 0.15) + j * 0.18, noise(0.1, 0.4, 25), 0.3)                 # amarrar
for j in range(5): add(mus, at('B11', 0.02) + j * 0.12, tone(note(84 + [0, 4, 7, 12, 16][j]), 1.0, 4, 'sine'), 0.13)
for x in np.arange(S['B12'][0], S['B12'][1], 0.3): add(sfx, x, tom(150, 0.12), 0.12)
add(sfx, S['B13'][0], tone(note(79), 0.8, 4), 0.2)
for j, m in enumerate([72, 76, 79, 84]): add(mus, S['B14'][0] + 0.2 + j * 0.14, tone(note(m), 0.9, 4), 0.12)
add(sfx, S['B15'][0], whoosh(0.8), 0.6); add(sfx, END - 1.6, tone(note(50), 1.6, 2), 0.4)
bed = mus + 0.6 * sfx; bed *= np.clip((END - t) / 0.5, 0, 1); bed = bed / np.max(np.abs(bed)) * 0.8
bedp = os.path.join(D, f'_bed_{PRE}.wav'); sf.write(bedp, np.stack([bed, np.roll(bed, 200)], 1).astype(np.float32), SR)
mix = os.path.join(D, f'_mix_{PRE}.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', VOZ, '-i', bedp, '-filter_complex',
                '[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=90,volume=1.8,asplit=2[v][sc];'
                '[1:a]volume=0.55[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=300[md];'
                '[v][md]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]',
                '-map', '[out]', '-ar', '44100', '-t', f'{END:.2f}', mix], check=True)

# ------------------------------------------------------------------ texto
def font(size, var=b'Black'):
    f = ImageFont.truetype(os.path.expanduser('~/.fonts/Montserrat.ttf'), size); f.set_variation_by_name(var); return f
FW = font(118); FT = font(84); FS = font(60, b'ExtraBold')
NUM = {'ONCE': '11', 'DIEZ': '10', 'QUINCE': '15', 'CIEN': '100'}
def word_img(w):
    c = clean(w); txt = NUM.get(c, w.strip(',.:;…').rstrip('.').upper())
    col = (255, 214, 64, 255) if c in KEY or c.rstrip(':') in KEY else (255, 255, 255, 255)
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
def ws(txt, k):
    try: return wstart(txt, *S[k])
    except StopIteration: return S[k][0]
T_FICUS = ws('ficus', 'B6'); T_CIEN = ws('cien', 'B12'); T_LLAMAN = ws('llaman', 'B14'); T_VIVO = ws('vivo', 'B11')
T_DEC = ws('decenas', 'B12'); T_KHASI = ws('khasi', 'B14')

# ------------------------------------------------------------------ video
cache = {}
def frames(k):
    if k not in cache: cache[k] = sorted(os.path.join(FR, k, f) for f in os.listdir(os.path.join(FR, k)) if f.endswith('.jpg'))
    return cache[k]
def framed(path, z, cx, cy):
    src = Image.open(path).convert('RGB'); sw, sh = src.size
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
    t0, t1, k, f0, f1, z, cx, cy, fx = c
    fr = frames(k)
    if f0 is not None: idx = int(f0 + (f1 - f0) * (g - t0) / (t1 - t0)); rel = None
    else:
        a, b = S[k]; rel = (g - a) / (b - a); idx = int(rel * n(k))
    idx = max(0, min(len(fr) - 1, idx))
    p = (g - t0) / 0.14
    zz = z * (1 + 0.08 * (1 - sm(p))) if p < 1 else z * (1 + 0.025 * (g - t0) / max(0.5, t1 - t0))
    img = framed(fr[idx], zz, cx, cy)
    al = sm((g - t0) / 0.15)
    if c is CLIPS[1]: tag(img, '+ FUERTE CADA AÑO', W / 2, 360, font(96), al, (140, 230, 120))
    if c is CLIPS[2]: tag(img, '0 CEMENTO · 0 CLAVOS', W / 2, 360, font(86), al, (255, 214, 64))
    if c is CLIPS[3]: tag(img, 'LLUVIA EXTREMA', W / 2, 360, font(110), al, (120, 210, 255))
    if fx == 'mystery':
        img = img.filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 205)))
        tag(img, '?', W / 2, 1380, font(int(420 * (1 + 0.06 * math.sin((g - t0) * 9)))), al, (255, 214, 64))
        tag(img, 'MATERIAL SECRETO', W / 2, 360, font(90), al, (255, 214, 64))
    if rel is not None:
        if k == 'B3' and rel > 0.25:
            a2 = sm((rel - 0.25) * 8); tag(img, '+11.000 MM', W / 2, 360, font(130), a2, (120, 210, 255)); tag(img, 'DE LLUVIA AL AÑO', W / 2, 470, FS, a2)
        if k == 'B6' and g > T_FICUS - 0.1: tag(img, 'FICUS ELÁSTICA', W / 2, 360, font(100), sm((g - T_FICUS + 0.1) / 0.3), (140, 230, 120))
        if k == 'B9':
            yr = 1 + int(min(14, rel * 15)); tag(img, f'AÑO {yr}', W / 2, 360, font(140), 1.0, (255, 214, 64))
        if k == 'B11' and g > T_VIVO - 0.6: tag(img, 'EL SECRETO:', W / 2, 330, FT, sm((g - T_VIVO + 0.6) / 0.3), (255, 214, 64)); tag(img, 'ESTÁ VIVO', W / 2, 440, font(110), sm((g - T_VIVO) / 0.3), (140, 230, 120))
        if k == 'B12' and g > T_DEC: tag(img, 'DECENAS DE PERSONAS', W / 2, 360, font(80), sm((g - T_DEC) / 0.3), (255, 255, 255))
        if k == 'B12' and g > T_CIEN: tag(img, '+100 AÑOS', W / 2, 470, font(110), sm((g - T_CIEN) / 0.3), (255, 214, 64))
        if k == 'B13': tag(img, '¡2 PISOS!', W / 2, 360, font(130), sm(rel * 6), (255, 214, 64))
        if k == 'B14' and g > T_LLAMAN:
            a2 = sm((g - T_LLAMAN) / 0.3); tag(img, 'PUENTES DE RAÍCES VIVAS', W / 2, 330, font(76), a2, (140, 230, 120))
            if g > T_KHASI - 0.3: tag(img, 'MEGHALAYA, INDIA', W / 2, 430, FS, sm((g - T_KHASI + 0.3) / 0.3))
    if (c[8] == 'scene' and p < 0.6) or (fx == 'hook' and p < 0.5):
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(150 * max(0, 1 - p / 0.6)))))
    for a2, b2, im in WIMG:
        if a2 <= g < b2:
            age = g - a2; k2 = min(1.0, age / 0.08); s2 = 1.18 - 0.18 * k2
            im2 = im.resize((int(im.width * s2), int(im.height * s2)), Image.BILINEAR) if s2 != 1 else im
            img.alpha_composite(im2, (int((W - im2.width) / 2), int(880 - im2.height / 2)))
            break
    ff.stdin.write(img.convert('RGB').tobytes())
    if f % 240 == 0: print('frame', f, '/', nf, flush=True)
ff.stdin.close(); ff.wait(); print('ok', OUTP)
