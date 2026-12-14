# Montaje de "El lago que mató un pueblo" (Lago Nyos) con las reglas de retención (CLAUDE.md §0).
# planos de ~1.5 s que mezclan tomas, algo nuevo en pantalla cada 0.5–1 s (contadores, rótulos), subtítulos de 1–3 palabras
# arriba con la palabra clave resaltada, y final que empalma con el primer fotograma (bucle).
# Uso: python3 compose_nyos.py <frames> <carpeta_voz> <prefijo> <salida.mp4>
import sys, os, json, subprocess, math, re
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

FR, D, PRE, OUTP = sys.argv[1:5]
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
    'L0': [('A1', 0.0, 0.5), ('A8', 0.3, 0.9)],
    'L1': [('A2', 0.0, 1.0)],
    'L2': [('A3', 0.0, 0.55), ('A3', 0.45, 1.0)],
    'L3': [('A4', 0.0, 1.0)],
    'L4': [('A5', 0.0, 0.5), ('A5', 0.5, 1.0)],
    'L5': [('A6', 0.0, 0.35), ('A6', 0.35, 1.0)],
    'L6': [('A7', 0.0, 1.0)],
    'L7': [('A8', 0.0, 0.6), ('A1', 0.4, 1.0)],
    'L8': [('A9', 0.0, 1.0)],
    'L9': [('A10', 0.0, 0.5), ('A10', 0.5, 1.0)],
    'L10': [('A11', 0.0, 1.0)],
    'L11': [('A12', 0.0, 1.0)],
    'L12': [('A13', 0.55, 0.75), ('A13', 0.75, 1.0), ('A13', 0.6, 0.9)],
    'L13': [('A14', 0.0, 0.35), ('A14', 0.35, 0.7), ('A14', 0.7, 1.0)],
    'L14': [('A15', 0.0, 0.58), ('A15', 0.56, 1.0)],
    'L15': [('A1', 0.0, 0.2)],
}
cache = {}
def frames(k):
    if k not in cache:
        d = os.path.join(FR, k)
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
        if (k == 'L0' and j == 0) or k == 'L15': z, cx, cy = 1.0, 0.5, 0.5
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
T_BOOM = ws('explota', 'L5')
DARK = (S['L2'][0], S['L12'][0])            # tramo de terror: escala menor grave
scale_hi = [57, 60, 62, 64, 67, 69, 72, 74]; scale_lo = [57, 60, 62, 63, 65, 67, 68, 72]
beat = 60 / 120; pat = [0, 2, 4, 2, 5, 4, 2, 1, 0, 2, 4, 6, 5, 4, 3, 2]
for k, x in enumerate(np.arange(0.0, END, beat / 2)):
    if T_BOOM - 0.6 < x < T_BOOM: continue                       # silencio tenso antes de la explosión
    dark = DARK[0] <= x < DARK[1]
    sc = scale_lo if dark else scale_hi
    add(mus, x, tone(note(sc[pat[k % 16]] - (12 if dark else 0)), 0.3, 10), 0.075)
    if k % 4 == 0: add(mus, x, tone(note([45, 45, 41, 40][(k // 8) % 4] if dark else [45, 48, 43, 45][(k // 8) % 4]), 0.6, 4), 0.2)
    if k % 4 == 2: add(mus, x, tom(100, 0.22), 0.14)
    if k % 2 == 1 and not dark: add(mus, x, noise(0.04, 0.8, 60), 0.05)
for c in CLIPS[1:]: add(sfx, c[0] - 0.1, whoosh(0.25), 0.5 if c[7] else 0.25)
def cricket(): nn = int(0.06 * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 60 * tt) > 0) * np.sin(np.pi * tt / 0.06)
for x in np.arange(0.0, S['L9'][0], 0.45): add(sfx, x + rng.uniform(0, 0.1), cricket(), 0.06)        # grillos de noche
add(sfx, 0.0, tom(50, 0.8), 0.7); add(sfx, 0.0, tone(note(33), 2.5, 1.2, 'sine'), 0.5)                 # golpe grave inicial
for j in range(10): add(sfx, at('L3', 0.2) + j * 0.12 + rng.uniform(0, 0.05), tone(rng.uniform(900, 1600), 0.07, 30, 'sine'), 0.1)  # burbujas
for x in np.arange(ws('agitó', 'L4'), S['L5'][0], 0.07): add(sfx, x, noise(0.05, 0.6, 40), 0.25)     # lata agitándose
add(sfx, T_BOOM, noise(2.5, 0.03, 1.0), 2.8); add(sfx, T_BOOM, tone(note(28), 2.0, 1.2, 'sine'), 1.0)  # explosión
a, b = S['L6']; sfx += 0.7 * lp(rng.standard_normal(N), 0.1) * env(a, S['L8'][0], 0.3)              # viento de la nube
for x in np.arange(S['L8'][0], S['L9'][0], 0.8): add(sfx, x, tom(55, 0.25), 0.6); add(sfx, x + 0.22, tom(50, 0.25), 0.45)  # latido
add(sfx, ws('mueren', 'L9'), tone(note(45), 2.5, 0.8, 'sine'), 0.3)
add(sfx, ws('rojo', 'L10'), tone(note(40), 1.5, 1.5, 'sine'), 0.4)
for j in range(3): add(sfx, at('L11', 0.2) + j * 0.3, tone(note(76 - j * 3), 0.25, 8), 0.12)
a, b = S['L12']; sfx += 0.35 * lp(rng.standard_normal(N), 0.35) * env(a + 0.2, b, 0.3)               # chorro de agua
add(sfx, ws('kivu', 'L13'), tone(note(36), 2.0, 1.5, 'sine'), 0.5); add(sfx, at('L13', 0.5), riser(2.0), 0.25)
for x in np.arange(S['L14'][0], S['L14'][0] + 2.0, 0.07): add(sfx, x, noise(0.05, 0.6, 40), 0.18)
add(sfx, at('L14', 0.6), noise(0.7, 0.5, 4), 0.9)                                                    # psssst
add(sfx, END - 1.1, riser(1.1), 0.35)
bed = mus + 0.6 * sfx; bed = bed / np.max(np.abs(bed)) * 0.8
bedp = os.path.join(D, f'_bed_{PRE}.wav'); sf.write(bedp, np.stack([bed, np.roll(bed, 200)], 1).astype(np.float32), SR)
mix = os.path.join(D, f'_mix_{PRE}.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(D, PRE + '.wav'), '-i', bedp, '-filter_complex',
                '[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=90,volume=1.8,apad,asplit=2[v][sc];'
                '[1:a]volume=0.55[m];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=300[md];'
                '[v][md]amix=inputs=2:duration=shortest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]',
                '-map', '[out]', '-ar', '44100', '-t', f'{END:.2f}', mix], check=True)

# ------------------------------------------------------------------ texto
def font(size, var=b'Black'):
    f = ImageFont.truetype(os.path.expanduser('~/.fonts/Montserrat.ttf'), size); f.set_variation_by_name(var); return f
KEY = {'LAGO', 'MIL', 'SETECIENTAS', 'NOCHE', 'AHOGÓ', 'CAMERÚN', 'GAS', 'FONDO', 'DIÓXIDO', 'CARBONO', 'REFRESCOS',
       'REFRESCO', 'LATA', 'GIGANTE', 'AGITÓ', 'EXPLOTA', 'NUBE', 'CIEN', 'KILÓMETROS', 'PESA', 'VALLE', 'PUEBLOS', 'VES',
       'AIRE', 'DUERMES', 'MUEREN', 'ANIMALES', 'ROJO', 'AZUL', 'NADIE', 'TUBOS', 'DESPACITO', 'KIVU', 'GRANDE', 'MILLONES',
       'AMIGO', 'AGITA', 'NOVECIENTOS', 'OCHENTA', 'SEIS', 'VEINTIUNO', 'AGOSTO', 'CUARENTA'}
NUM = {'VEINTIUNO': '21', 'CIEN': '100', 'DOS': '2'}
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
    ('L0', 'mil', lambda u: f'{fmt(int(1700 * u))} PERSONAS', 1380, 110, R, 0.8),
    ('L0', 'ahogó', lambda u: 'NADIE SE AHOGÓ', 1510, 80, WH, 0),
    ('L1', 'camerún', lambda u: 'CAMERÚN, ÁFRICA', 1380, 100, G, 0),
    ('L2', 'gas', lambda u: 'GAS ATRAPADO', 1380, 120, B, 0),
    ('L3', 'dióxido', lambda u: 'CO2', 1380, 200, WH, 0),
    ('L3', 'refrescos', lambda u: '= GAS DE REFRESCO', 1540, 80, Y, 0),
    ('L4', 'agitó', lambda u: '¡AGITADA!', 1380, 140, R, 0),
    ('L5', 'veintiuno', lambda u: '21 / AGO / 1986', 1380, 110, Y, 0),
    ('L5', 'explota', lambda u: '¡BOOM!', 1530, 170, R, 0),
    ('L6', 'cien', lambda u: f'{int(100 * u)} KM/H', 1380, 170, Y, 0.6),
    ('L7', 'pesa', lambda u: 'MÁS PESADO QUE EL AIRE', 1380, 80, B, 0),
    ('L7', 'pueblos', lambda u: '¡DIRECTO AL PUEBLO!', 1500, 86, R, 0),
    ('L8', 'ves', lambda u: 'INVISIBLE', 1380, 140, WH, 0),
    ('L9', 'mil', lambda u: f'{fmt(int(1746 * u))} PERSONAS', 1380, 110, R, 0.9),
    ('L9', 'tres', lambda u: f'{fmt(int(3500 * u))} ANIMALES', 1510, 90, WH, 0.8),
    ('L10', 'rojo', lambda u: 'DE AZUL A ROJO', 1380, 110, R, 0),
    ('L11', 'nadie', lambda u: 'NADIE SABE POR QUÉ', 1380, 100, Y, 0),
    ('L12', 'tubos', lambda u: 'TUBOS QUE SACAN EL GAS', 1380, 80, B, 0),
    ('L12', 'despacito', lambda u: 'DESDE 2001', 1500, 90, WH, 0),
    ('L13', 'kivu', lambda u: 'LAGO KIVU', 1360, 130, Y, 0),
    ('L13', 'dos', lambda u: f'{fmt(int(2000000 * u))} PERSONAS', 1500, 90, R, 1.0),
    ('L14', 'amigo', lambda u: 'ENVÍASELO A ESE AMIGO', 1380, 90, Y, 0),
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
    if k == 'L15': idx = int(fb * (len(fr) - 1) * (1 - u))      # rebobina hacia el fotograma 0 para empalmar con el inicio
    p = (g - t0) / 0.12
    if t0 == 0 or k == 'L15': zz = z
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
