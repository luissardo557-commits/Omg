# Montaje v2 de "El faro sobre rieles" con las reglas de retención (CLAUDE.md §0):
# planos de ~1.5 s que mezclan tomas, algo nuevo en pantalla cada 0.5–1 s (contadores, rótulos), subtítulos de 1–3 palabras
# arriba con la palabra clave resaltada, y final que empalma con el primer fotograma (bucle).
# Uso: python3 compose_faro2.py <frames_v1> <frames_v2> <carpeta_voz> <prefijo> <salida.mp4>
import sys, os, json, subprocess, math, re
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

FR1, FR2, D, PRE, OUTP = sys.argv[1:6]
W, H, FPS, SR = 1080, 1920, 24, 44100
cuts = json.load(open(os.path.join(D, PRE + '_cuts.json')))
words = json.load(open(os.path.join(D, PRE + '_words.json')))
END = round(words[-1][1] + 0.35, 2)          # sin cola muda: el final empalma con el inicio
cuts[-1][1] = END
S = {k: (a, cuts[i + 1][1]) for i, (k, a) in enumerate(cuts[:-1])}
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def eo(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def clean(w): return re.sub(r'[¡!¿?,.:;…"]', '', w).upper()
def ws(txt, k):
    a, b = S[k]
    return next((w[0] for w in words if a - 0.05 <= w[0] < b and clean(w[2]) == txt.upper()), a)

# ------------------------------------------------------------------ fuentes por escena: (toma, desde, hasta) en fracción de la toma
SRC = {
    'S0': [('F0', 0.0, 0.45), ('F16', 0.15, 0.6)],
    'S1': [('F5', 0.1, 0.7), ('F7', 0.1, 0.8)],
    'S2': [('N1', 0.0, 0.5), ('N1', 0.5, 1.0), ('N1', 0.2, 0.7)],
    'S3': [('N2', 0.0, 1.0)],
    'S4': [('N3', 0.0, 0.45), ('N3', 0.4, 0.75), ('N3', 0.7, 1.0)],
    'S5': [('F20', 0.0, 0.5), ('F3', 0.0, 1.0)],
    'S6': [('F8', 0.0, 1.0), ('F9', 0.1, 1.0)],
    'S7': [('N4', 0.0, 0.55), ('N4', 0.45, 1.0)],
    'S8': [('F14', 0.0, 1.0)],
    'S9': [('F11', 0.0, 0.5), ('F11', 0.5, 1.0)],
    'S10': [('F12', 0.1, 0.9), ('F13', 0.0, 1.0)],
    'S11': [('F15', 0.0, 0.5), ('F18', 0.0, 0.6)],
    'S12': [('F15', 0.5, 1.0), ('F16', 0.3, 1.0)],
    'S13': [('F17', 0.0, 1.0)],
    'S14': [('F18', 0.3, 1.0), ('F19', 0.0, 1.0)],
    'S15': [('F20', 0.3, 1.0), ('F1', 0.0, 1.0)],
    'S16': [('F21', 0.0, 1.0)],
    'S17': [('F0', 0.0, 0.18)],
}
cache = {}
def frames(k):
    if k not in cache:
        d = os.path.join(FR2 if k.startswith('N') else FR1, k)
        cache[k] = sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith('.jpg'))
    return cache[k]

FRAMES = [(1.0, 0.5, 0.5), (1.28, 0.5, 0.55), (1.14, 0.42, 0.5), (1.22, 0.58, 0.45), (1.06, 0.5, 0.5), (1.3, 0.5, 0.6)]
TARGET = 1.5; fi = 0; CLIPS = []
for k, (a, b) in S.items():
    m = max(1, round((b - a) / TARGET)); bounds = [a]
    for j in range(1, m):
        x = a + (b - a) * j / m
        cand = [w[0] for w in words if a + 0.6 < w[0] < b - 0.6]
        if cand: x = min(cand, key=lambda c: abs(c - x))
        if x - bounds[-1] > 0.6: bounds.append(x)
    bounds.append(b)
    for j, (t0, t1) in enumerate(zip(bounds[:-1], bounds[1:])):
        z, cx, cy = FRAMES[fi % len(FRAMES)]; fi += 1
        if (k == 'S0' and j == 0) or k == 'S17': z, cx, cy = 1.0, 0.5, 0.5
        src = SRC[k][j % len(SRC[k])]
        CLIPS.append((t0, t1, k, src, z, cx, cy, j == 0 and t0 > 0))
print(len(CLIPS), 'planos; corte medio', round(END / len(CLIPS), 2), 's; duración', END)

# ------------------------------------------------------------------ audio
N = int(END * SR); t = np.arange(N) / SR; rng = np.random.default_rng(11)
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
def whistle(d=0.9):
    nn = int(d * SR); tt = np.arange(nn) / SR; e = np.minimum(1, tt / 0.05) * np.minimum(1, (d - tt) / 0.15)
    return sum(np.sin(2 * np.pi * f * tt) for f in (523, 659, 784)) / 3 * e * (1 + 0.1 * np.sin(2 * np.pi * 6 * tt))
def hiss(d): nn = int(d * SR); tt = np.arange(nn) / SR; return (rng.standard_normal(nn) - lp(rng.standard_normal(nn), 0.3)) * np.minimum(1, tt / 0.05) * np.exp(-tt * 2)
def note(m): return 440 * 2 ** ((m - 69) / 12)
def at(k, frac): a, b = S[k]; return a + (b - a) * frac
mus = np.zeros(N); sfx = np.zeros(N)
T_JAB = ws('jabón', 'S12')
DARK = (S['S2'][0], S['S5'][0])              # tramo oscuro (naufragios, tormenta, 1935): música grave y tensa
scale_hi = [60, 62, 64, 67, 69, 72, 74, 76]; scale_lo = [57, 59, 60, 62, 64, 65, 67, 69]
beat = 60 / 126; pat = [0, 2, 4, 2, 5, 4, 2, 1, 0, 2, 4, 6, 5, 4, 3, 2]
for k, x in enumerate(np.arange(0.0, END, beat / 2)):
    if T_JAB - 0.45 < x < T_JAB: continue
    dark = DARK[0] <= x < DARK[1]
    sc = scale_lo if dark else scale_hi
    add(mus, x, tone(note(sc[pat[k % 16]] - (12 if dark else 0)), 0.3, 10), 0.07 if dark else 0.08)
    if k % 4 == 0: add(mus, x, tone(note([45, 45, 41, 43][(k // 8) % 4] if dark else [48, 48, 53, 55][(k // 8) % 4]), 0.6, 4), 0.2)
    if k % 4 == 2: add(mus, x, tom(110, 0.2), 0.13)
    if k % 2 == 1 and not dark: add(mus, x, noise(0.04, 0.8, 60), 0.05)
for c in CLIPS[1:]: add(sfx, c[0] - 0.1, whoosh(0.25), 0.5 if c[7] else 0.25)
add(sfx, 0.0, tom(55, 0.6), 0.6); add(sfx, 0.15, whistle(0.9), 0.3)
for x in np.arange(0.2, S['S1'][0], 0.4): add(sfx, x, noise(0.07, 0.5, 30), 0.12)
for j in range(8): add(sfx, ws('jabón', 'S0') + j * 0.1, tone(rng.uniform(900, 1500), 0.08, 30, 'sine'), 0.1)
add(sfx, at('S1', 0.3), noise(1.6, 0.08, 1.6), 1.3)                                                   # ola
a, b = S['S2']; sfx += 0.7 * lp(rng.standard_normal(N), 0.02) * env(a, b, 0.2); add(sfx, a, tone(note(28), 2.5, 1.2, 'sine'), 0.8)  # bajo el agua
a, b = S['S3']; sfx += 0.8 * lp(rng.standard_normal(N), 0.5) * env(a, S['S4'][0] + 1.0, 0.2); add(sfx, at('S3', 0.45), noise(2.0, 0.03, 1.2), 2.4)  # lluvia + trueno
add(sfx, ws('apagaron', 'S4'), noise(0.05, 0.9, 60), 0.6); add(sfx, ws('apagaron', 'S4'), tone(note(33), 2.0, 1.0, 'sine'), 0.6)  # clac + caída
for j, m in enumerate([72, 76, 79]): add(mus, ws('brillar', 'S5') + j * 0.1, tone(note(m), 0.8, 4, 'sine'), 0.13)
for j in range(9): add(sfx, ws('parte', 'S6') + j * 0.09 + rng.uniform(0, 0.04), noise(0.12, 0.35, 25), 0.5)
for j in range(3): add(sfx, ws('juicio', 'S7') + j * 0.32, tom(140, 0.18), 0.8)                      # mazo
a, b = S['S7']; sfx += 0.25 * lp(rng.standard_normal(N), 0.25) * env(a, b, 0.2)                     # murmullo
add(sfx, at('S9', 0.05), rng.standard_normal(int(0.9 * SR)) * np.sin(2 * np.pi * 900 * np.arange(int(0.9 * SR)) / SR) * 0.4, 0.2)
for j in range(4): add(sfx, at('S9', 0.45) + j * 0.15, tom(70, 0.25), 0.35)
add(sfx, at('S10', 0.1), hiss(2.0), 0.22); add(sfx, at('S10', 0.1), riser(1.8), 0.2)
a, b = S['S11']; sfx += 0.5 * lp(rng.standard_normal(N), 0.06) * env(a, b, 0.2)
add(sfx, T_JAB, tone(note(36), 0.8, 4, 'sine'), 0.5)
for j in range(10): add(sfx, T_JAB + j * 0.1 + rng.uniform(0, 0.04), tone(rng.uniform(900, 1500), 0.08, 30, 'sine'), 0.12)
add(sfx, at('S13', 0.1), tone(note(43), 1.2, 1.5, 'sine'), 0.15)
for j in range(12): add(sfx, at('S14', 0.4) + rng.uniform(0, 1.0), noise(0.03, 0.9, 80), 0.35)
for j, m in enumerate([72, 76, 79, 84]): add(mus, S['S15'][0] + 0.1 + j * 0.12, tone(note(m), 0.9, 4), 0.12)
add(sfx, at('S16', 0.05), tone(note(88), 0.25, 9, 'sine'), 0.15)
add(sfx, END - 1.1, riser(1.1), 0.35)
bed = mus + 0.6 * sfx; bed = bed / np.max(np.abs(bed)) * 0.8
bedp = os.path.join(D, f'_bed2_{PRE}.wav'); sf.write(bedp, np.stack([bed, np.roll(bed, 200)], 1).astype(np.float32), SR)
mix = os.path.join(D, f'_mix2_{PRE}.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(D, PRE + '.wav'), '-i', bedp, '-filter_complex',
                '[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=90,volume=1.8,apad,asplit=2[v][sc];'
                '[1:a]volume=0.55[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=300[md];'
                '[v][md]amix=inputs=2:duration=shortest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]',
                '-map', '[out]', '-ar', '44100', '-t', f'{END:.2f}', mix], check=True)

# ------------------------------------------------------------------ texto
def font(size, var=b'Black'):
    f = ImageFont.truetype(os.path.expanduser('~/.fonts/Montserrat.ttf'), size); f.set_variation_by_name(var); return f
KEY = {'FARO', 'TONELADAS', 'JABÓN', 'MAR', 'TRAGANDO', 'BARCOS', 'HUNDIDOS', 'CEMENTERIO', 'ATLÁNTICO', 'AVISA', 'APAGARON',
       'ABANDONARON', 'BRILLAR', 'REGRESÓ', 'LADRILLO', 'PARTE', 'JUICIO', 'ROMPERLO', 'BASE', 'VIGAS', 'ACERO', 'CIEN', 'GATOS',
       'RIELES', 'DIEZ', 'PIES', 'VEINTITRÉS', 'KILÓMETRO', 'PIE', 'CAPE', 'HATTERAS', 'ALTO', 'AMIGO', 'IMPOSIBLE', 'CUATRO',
       'MIL', 'OCHOCIENTAS', 'TREINTA', 'CINCUENTA', 'HIDRÁULICOS', 'ARRASTRAS', 'ENVÍASELO', 'UNIDOS', 'ESTADOS'}
NUM = {'DIEZ': '10', 'CIEN': '100', 'VEINTITRÉS': '23'}
FC = font(84)
# grupos de 1–3 palabras; se corta en puntuación
groups = []; cur = []
for w in words:
    cur.append(w)
    if len(cur) == 3 or re.search(r'[,.:;?!…]$', w[2]) or len(' '.join(x[2] for x in cur)) > 16:
        groups.append(cur); cur = []
if cur: groups.append(cur)
def cap_img(g):
    toks = [(NUM.get(clean(w[2]), re.sub(r'[,.:;…]+$', '', w[2]).upper()), clean(w[2]) in KEY) for w in g]
    d = ImageDraw.Draw(Image.new('RGBA', (10, 10))); sp = d.textlength(' ', font=FC)
    ws_ = [d.textlength(tx, font=FC) for tx, _ in toks]; tw = sum(ws_) + sp * (len(toks) - 1)
    im = Image.new('RGBA', (int(tw) + 80, 150), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); x = 40
    for (tx, key), wd in zip(toks, ws_):
        if key: dr.rounded_rectangle((x - 12, 22, x + wd + 12, 128), 18, fill=(255, 214, 64, 255))
        dr.text((x, 75), tx, font=FC, fill=(20, 20, 20, 255) if key else (255, 255, 255, 255), anchor='lm',
                stroke_width=0 if key else 8, stroke_fill=(0, 0, 0, 255))
        x += wd + sp
    if im.width > W - 40: r = (W - 40) / im.width; im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    return im
GIMG = []
for i, g in enumerate(groups):
    b = groups[i + 1][0][0] if i + 1 < len(groups) else END
    GIMG.append((g[0][0], b, cap_img(g)))
def tag(img, text, x, y, size, alpha=1.0, col=(255, 255, 255), scale=1.0):
    if alpha <= 0: return
    f = font(max(20, int(size * scale)))
    while ImageDraw.Draw(img).textlength(text, font=f) + 16 > W - 90 and f.size > 30: f = font(f.size - 4)
    ImageDraw.Draw(img).text((x, y), text, font=f, fill=col + (int(255 * alpha),), stroke_width=9, stroke_fill=(0, 0, 0, int(255 * alpha)), anchor='mm')
Y, B, G, R, WH = (255, 214, 64), (120, 210, 255), (140, 230, 120), (255, 110, 100), (255, 255, 255)
def fmt(n): return f'{n:,}'.replace(',', '.')
# rótulos/contadores: (escena, palabra disparadora, función(u)->texto, y, tamaño, color, duración del conteo)
LBL = [
    ('S0', 'cuatro', lambda u: f'{fmt(int(4800 * u))} TONELADAS', 1380, 100, Y, 0.8),
    ('S1', 'mar', lambda u: '¡SE LO TRAGA EL MAR!', 1380, 86, B, 0),
    ('S2', 'cientos', lambda u: 'CIENTOS DE NAUFRAGIOS', 1380, 86, R, 0),
    ('S2', 'cementerio', lambda u: 'CEMENTERIO DEL ATLÁNTICO', 1490, 64, WH, 0),
    ('S3', 'avisa', lambda u: '¿QUIÉN AVISA?', 1380, 110, Y, 0),
    ('S4', 'mil', lambda u: str(1900 + int(35 * u)), 1380, 170, Y, 0.7),
    ('S4', 'apagaron', lambda u: 'APAGADO Y ABANDONADO', 1520, 74, R, 0),
    ('S5', 'mil', lambda u: str(1935 + int(15 * u)), 1380, 170, G, 0.6),
    ('S5', 'regresó', lambda u: 'EL MAR VUELVE', 1520, 90, B, 0),
    ('S6', 'ladrillo', lambda u: 'DE LADRILLO', 1380, 120, R, 0),
    ('S7', 'juicio', lambda u: '¡A JUICIO!', 1380, 140, R, 0),
    ('S8', 'romperlo', lambda u: '¿SIN ROMPERLO?', 1380, 110, Y, 0),
    ('S9', 'vigas', lambda u: 'VIGAS DE ACERO', 1380, 110, B, 0),
    ('S10', 'cien', lambda u: f'{int(100 * u)} GATOS HIDRÁULICOS', 1380, 90, Y, 0.7),
    ('S11', 'cuatro', lambda u: f'{fmt(int(4800 * u))} TONELADAS', 1380, 100, Y, 0.7),
    ('S12', 'rieles', lambda u: 'RIELES +', 1300, 110, B, 0),
    ('S12', 'jabón', lambda u: 'JABÓN', 1440, 190, (255, 150, 210), 0),
    ('S13', 'diez', lambda u: f'DÍA 1: {round(10 * u)} PIES', 1380, 110, R, 0.4),
    ('S14', 'veintitrés', lambda u: f'DÍA {1 + int(22 * u)}', 1360, 160, Y, 0.6),
    ('S14', 'kilómetro', lambda u: '≈ 1 KM', 1500, 110, G, 0),
    ('S15', 'cape', lambda u: 'CAPE HATTERAS', 1360, 120, Y, 0),
    ('S15', 'alto', lambda u: 'EL FARO DE LADRILLO MÁS ALTO DE EE. UU.', 1480, 54, WH, 0),
    ('S16', 'amigo', lambda u: 'ENVÍASELO A ESE AMIGO', 1380, 120, Y, 0),
]
LT = [(k, ws(w, k), f, y, sz, col, cd) for k, w, f, y, sz, col, cd in LBL]

# ------------------------------------------------------------------ video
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
    t0, t1, k, (sk, fa, fb), z, cx, cy, first = c
    fr = frames(sk); u = (g - t0) / (t1 - t0)
    idx = int((fa + (fb - fa) * u) * (len(fr) - 1))
    if k == 'S17': idx = int(fb * (len(fr) - 1) * (1 - u))      # rebobina hacia el fotograma 0 para empalmar con el inicio
    p = (g - t0) / 0.12
    if t0 == 0 or k == 'S17': zz = z
    else: zz = z * (1 + 0.09 * (1 - sm(p))) if p < 1 else z * (1 + 0.03 * u)
    img = framed(fr[max(0, min(len(fr) - 1, idx))], zz, cx, cy)
    for k2, ts, fn, y, sz, col, cd in LT:
        if k2 == k and g >= ts - 0.03:
            age = g - ts + 0.03; pop = 1.25 - 0.25 * eo(age / 0.15)
            tag(img, fn(eo(age / cd) if cd else 1.0), W / 2, y, sz, min(1, age / 0.08), col, pop)
    if first and p < 0.5:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(140 * max(0, 1 - p / 0.5)))))
    for a2, b2, im in GIMG:
        if a2 <= g < b2:
            s2 = 1.12 - 0.12 * min(1.0, (g - a2) / 0.08)
            im2 = im.resize((int(im.width * s2), int(im.height * s2)), Image.BILINEAR) if s2 != 1 else im
            img.alpha_composite(im2, (int((W - im2.width) / 2), int(330 - im2.height / 2)))
            break
    ff.stdin.write(img.convert('RGB').tobytes())
    if f % 240 == 0: print('frame', f, '/', nf, flush=True)
ff.stdin.close(); ff.wait(); print('ok', OUTP)
