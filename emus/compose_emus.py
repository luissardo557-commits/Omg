# Montaje de "La guerra de los emús" (pregunta madre abierta hasta el final: ¿quién ganó?) en el estilo del video de referencia 1: colores saturados, humor,
# palabra GRANDE en el centro con rebote, una acción nueva cada ~1.3 s, efectos de caricatura y final en bucle.
# planos de ~1.5 s que mezclan tomas, algo nuevo en pantalla cada 0.5–1 s (contadores, rótulos), subtítulos de 1–3 palabras
# arriba con la palabra clave resaltada, y final que empalma con el primer fotograma (bucle).
# Uso: python3 compose_emus.py <frames> <carpeta_voz> <prefijo> <salida.mp4>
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
    'E0': [('D0', 0.0, 0.55), ('D0', 0.5, 1.0)],
    'E1': [('D1', 0.0, 0.35), ('D1', 0.3, 0.7), ('D1', 0.65, 1.0)],
    'E2': [('D2', 0.0, 0.55), ('D2', 0.5, 1.0)],
    'E3': [('D3', 0.0, 0.55), ('D3', 0.5, 1.0)],
    'E4': [('D4', 0.0, 0.35), ('D4', 0.3, 0.7), ('D4', 0.65, 1.0)],
    'E5': [('D5', 0.0, 0.35), ('D5', 0.3, 0.7), ('D5', 0.65, 1.0)],
    'E6': [('D6', 0.0, 0.55), ('D6', 0.5, 1.0)],
    'E7': [('D7', 0.0, 0.55), ('D7', 0.5, 1.0)],
    'E8': [('D8', 0.0, 0.35), ('D8', 0.3, 0.7), ('D8', 0.65, 1.0)],
    'E9': [('D9', 0.0, 0.55), ('D9', 0.5, 1.0)],
    'E10': [('D10', 0.0, 0.35), ('D10', 0.3, 0.7), ('D10', 0.65, 1.0)],
    'E11': [('D11', 0.0, 1.0)],
    'E12': [('D12', 0.0, 0.35), ('D12', 0.3, 0.7), ('D12', 0.65, 1.0)],
    'E13': [('D13', 0.0, 0.55), ('D13', 0.5, 1.0)],
    'E14': [('D0', 0.0, 0.15)],
}
cache = {}
def frames(k):
    if k not in cache:
        d = os.path.join(FR, k)
        cache[k] = sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith('.jpg'))
    return cache[k]

FRAMES = [(1.0, 0.5, 0.5), (1.28, 0.5, 0.55), (1.14, 0.42, 0.5), (1.22, 0.58, 0.45), (1.06, 0.5, 0.5), (1.3, 0.5, 0.6)]
TARGET = 1.35; fi = 0; CLIPS = []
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
        if (k == 'E0' and j == 0) or k == 'E14': z, cx, cy = 1.0, 0.5, 0.5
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
T_UP = ws('ganaron', 'E11')
scale_hi = [60, 62, 64, 67, 69, 72, 74, 76]
beat = 60 / 128; pat = [0, 2, 4, 5, 4, 2, 4, 7, 0, 2, 4, 6, 5, 4, 3, 2]
for k, x in enumerate(np.arange(0.0, END, beat / 2)):
    if T_UP - 0.7 < x < T_UP: continue                            # silencio tenso antes de la respuesta (¿quién ganó?)
    add(mus, x, tone(note(scale_hi[pat[k % 16]]), 0.25, 12), 0.08)
    if k % 4 == 0: add(mus, x, tone(note([48, 53, 55, 48][(k // 8) % 4]), 0.45, 5), 0.2)
    if k % 4 == 2: add(mus, x, tom(150, 0.15), 0.13)
    if k % 2 == 1: add(mus, x, noise(0.03, 0.85, 70), 0.06)
def pop_s(): nn = int(0.09 * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * (300 + 1800 * tt / 0.09) * tt) * np.exp(-tt * 30)
def boing(d=0.5): nn = int(d * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * (180 + 90 * np.sin(2 * np.pi * 9 * tt)) * tt) * np.exp(-tt * 5)
def squeak(d=0.35): nn = int(d * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * (900 + 300 * np.sin(2 * np.pi * 14 * tt)) * tt) * np.sin(np.pi * tt / d)
def slide_up(d=0.8): nn = int(d * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * (200 * tt + 500 * tt * tt / d)) * np.sin(np.pi * tt / d)
for c in CLIPS[1:]:
    add(sfx, c[0] - 0.1, whoosh(0.22), 0.45 if c[7] else 0.2)
    if c[7]: add(sfx, c[0], pop_s(), 0.35)                           # "pop" en cada escena nueva
for j in range(14): add(sfx, 0.05 + j * 0.09, pop_s(), 0.22)                                          # globos inflándose
def glug(d=0.5):   # sonido viscoso de jarabe
    nn = int(d * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * (90 + 60 * np.sin(2 * np.pi * 6 * tt)) * tt) * np.exp(-tt * 3)
def rumble(d): return lp(rng.standard_normal(int(d * SR)), 0.02) * 6
def drip(): nn = int(0.12 * SR); tt = np.arange(nn) / SR; return np.sin(2 * np.pi * (500 + 900 * tt / 0.12) * tt) * np.exp(-tt * 40)
def burst(t0, n=10, gap=0.07):
    for j in range(n): add(sfx, t0 + j * gap, noise(0.05, 0.9, 40), 0.55); add(sfx, t0 + j * gap, tom(120, 0.06), 0.4)
def chime(t0, m=84, v=0.16): add(sfx, t0, tone(note(m), 0.5, 5, 'sine'), v); add(sfx, t0 + 0.08, tone(note(m + 7), 0.5, 5, 'sine'), v * 0.8)
def wah(t0): add(sfx, t0, tone(note(55), 0.35, 4, 'sine'), 0.25); add(sfx, t0 + 0.3, tone(note(50), 0.6, 3, 'sine'), 0.25)
def honk(t0): add(sfx, t0, squeak(0.25), 0.3)
add(sfx, 0.1, rumble(3.5), 0.35); add(sfx, 0.3, slide_up(0.7), 0.25)
add(sfx, at('E1', 0.1), whoosh(0.8), 0.4)
for j in range(10): add(sfx, at('E1', 0.15) + j * 0.35, squeak(0.12), 0.12)                  # graznidos de la manada
add(sfx, ws('veteranos', 'E2'), tom(90, 0.4), 0.5)
chime(ws('plan', 'E3'), 76, 0.14); add(sfx, ws('ganó', 'E3'), slide_up(1.0), 0.25)
burst(at('E4', 0.18), 16); add(sfx, ws('grupitos', 'E4'), whoosh(0.6), 0.4)
a, b = S['E5']; add(sfx, a, rumble(b - a), 0.5)
for j in range(5): honk(at('E5', 0.3) + j * 0.9)
add(sfx, ws('aguantan', 'E6'), boing(0.5), 0.35); add(sfx, ws('siguen', 'E6'), whoosh(0.5), 0.3)
burst(at('E7', 0.0), 6); add(sfx, ws('atascan', 'E7'), tom(60, 0.3), 0.6); wah(ws('atascan', 'E7') + 0.2)
for j in range(5): add(sfx, at('E8', 0.05) + j * 0.55, whoosh(0.25), 0.3)
add(sfx, ws('enfrentaría', 'E8'), tom(80, 0.4), 0.5)
a, b = S['E9']; add(sfx, a, rumble(b - a), 0.6); wah(ws('retira', 'E9'))
for j in range(10): add(sfx, at('E10', 0.15) + j * 0.36, tom(950, 0.04), 0.3)
add(sfx, ws('novecientos', 'E10'), riser(0.8), 0.3)
add(sfx, T_UP, whoosh(0.8), 0.7)
for j, m in enumerate([72, 76, 79, 84, 88]): add(mus, T_UP + 0.05 + j * 0.1, tone(note(m), 0.9, 4), 0.14)   # fanfarria de victoria... de los pájaros
for j in range(6): honk(T_UP + 0.1 + j * 0.22)
for j in range(8): chime(ws('recompensas', 'E12') + j * 0.18, 90 + (j % 3), 0.1)
chime(ws('amigo', 'E13'), 88, 0.15)
add(sfx, END - 1.0, riser(1.0), 0.3)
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
KEY = {'EJÉRCITO', 'PÁJAROS', 'AMETRALLADORAS', 'EMÚS', 'TRIGO', 'VETERANOS', 'BALAS', 'GANÓ', 'GANARON', 'PRIMER', 'SEGUNDO',
       'ATASCAN', 'RETIRA', 'NOVECIENTOS', 'DIEZ', 'VEINTE', 'GUERRA', 'RECOMPENSAS', 'AMIGO', 'PÁJARO', 'PERIÓDICOS', 'SE', 'BURLAN',
       'GRUPITOS', 'CAMIÓN', 'AUSTRALIA', 'NADIE', 'ATINA', 'AGUANTAN', 'CAZADORES', 'IMAGINA', 'FINAL', 'SOLDADOS', 'MAYOR'}
NUM = {'VEINTE': '20', 'DIEZ': '10', 'TRESCIENTOS': '300'}
FW = font(150)
def word_img(w):
    c = clean(w); txt = NUM.get(c, re.sub(r'[,.:;…]+$', '', w).upper())
    col = (255, 214, 64, 255) if c in KEY else (255, 255, 255, 255)
    d = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    bb = d.textbbox((0, 0), txt, font=FW, stroke_width=12)
    im = Image.new('RGBA', (bb[2] - bb[0] + 50, bb[3] - bb[1] + 50), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.text((25 - bb[0] + 7, 25 - bb[1] + 9), txt, font=FW, fill=(0, 0, 0, 130), stroke_width=12, stroke_fill=(0, 0, 0, 130))
    dr.text((25 - bb[0], 25 - bb[1]), txt, font=FW, fill=col, stroke_width=12, stroke_fill=(0, 0, 0, 255))
    if im.width > W - 60: r = (W - 60) / im.width; im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    return im
WIMG = [(w[0], w[1], word_img(w[2])) for w in words]
for i in range(len(WIMG) - 1):
    a_, b_, im_ = WIMG[i]
    if WIMG[i + 1][0] - b_ < 0.35: WIMG[i] = (a_, WIMG[i + 1][0], im_)
def tag(img, text, x, y, size, alpha=1.0, col=(255, 255, 255), scale=1.0):
    if alpha <= 0: return
    f = font(max(20, int(size * scale)))
    while ImageDraw.Draw(img).textlength(text, font=f) + 16 > W - 90 and f.size > 30: f = font(f.size - 4)
    ImageDraw.Draw(img).text((x, y), text, font=f, fill=col + (int(255 * alpha),), stroke_width=9, stroke_fill=(0, 0, 0, int(255 * alpha)), anchor='mm')
Y, B, G, R, WH = (255, 214, 64), (120, 210, 255), (140, 230, 120), (255, 110, 100), (255, 255, 255)
def fmt(n): return f'{n:,}'.replace(',', '.')
# rótulos/contadores: (escena, palabra disparadora, función(u)->texto, y, tamaño, color, duración del conteo)
LBL = [
    ('E1', 'australia', lambda u: 'AUSTRALIA 1932', 1400, 110, WH, 0),
    ('E1', 'veinte', lambda u: f'{fmt(int(20000 * u))} EMÚS', 1540, 120, Y, 0.8),
    ('E2', 'veteranos', lambda u: 'VETERANOS DE GUERRA', 1400, 95, WH, 0),
    ('E3', 'dos', lambda u: '2 AMETRALLADORAS', 1400, 100, WH, 0),
    ('E3', 'diez', lambda u: f'{fmt(int(10000 * u))} BALAS', 1540, 120, Y, 0.7),
    ('E3', 'ganó', lambda u: '¿QUIÉN GANÓ?', 1400, 140, R, 0),
    ('E4', 'primer', lambda u: 'DÍA 1', 1400, 150, G, 0),
    ('E4', 'grupitos', lambda u: '¡SE DIVIDEN!', 1540, 120, Y, 0),
    ('E5', 'segundo', lambda u: 'DÍA 2', 1400, 150, G, 0),
    ('E5', 'atina', lambda u: '¡NADIE ATINA!', 1540, 110, R, 0),
    ('E6', 'aguantan', lambda u: '¡NO SE RINDEN!', 1400, 120, Y, 0),
    ('E7', 'atascan', lambda u: '¡SE ATASCAN!', 1400, 130, R, 0),
    ('E8', 'burlan', lambda u: 'LOS PERIÓDICOS SE BURLAN', 1400, 85, Y, 0),
    ('E9', 'retira', lambda u: 'EL EJÉRCITO SE RETIRA', 1400, 95, R, 0),
    ('E10', 'novecientos', lambda u: f'{int(986 * u)} EMÚS', 1400, 140, Y, 0.8),
    ('E10', 'diez', lambda u: '≈ 10 BALAS POR EMÚ', 1540, 95, WH, 0),
    ('E11', 'ganaron', lambda u: '¡GANARON LOS EMÚS!', 1400, 110, G, 0),
    ('E12', 'recompensas', lambda u: 'RECOMPENSAS $$$', 1400, 120, Y, 0),
    ('E13', 'amigo', lambda u: 'ENVÍASELO A ESE AMIGO', 1400, 90, Y, 0),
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
    if k == 'E14': idx = int(fb * (len(fr) - 1) * (1 - u))      # rebobina hacia el fotograma 0 para empalmar con el inicio
    p = (g - t0) / 0.12
    if t0 == 0 or k == 'E14': zz = z
    else: zz = z * (1 + 0.09 * (1 - sm(p))) if p < 1 else z * (1 + 0.03 * u)
    img = framed(fr[max(0, min(len(fr) - 1, idx))], zz, cx, cy)
    for k2, ts, fn, y, sz, col, cd in LT:
        if k2 == k and g >= ts - 0.03:
            age = g - ts + 0.03; pop = 1.25 - 0.25 * eo(age / 0.15)
            tag(img, fn(eo(age / cd) if cd else 1.0), W / 2, y, sz, min(1, age / 0.08), col, pop)
    if first and p < 0.5:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(140 * max(0, 1 - p / 0.5)))))
    for a2, b2, im in WIMG:
        if a2 <= g < b2:
            k3 = min(1.0, (g - a2) / 0.08); s2 = 1.25 - 0.25 * k3
            im2 = im.resize((int(im.width * s2), int(im.height * s2)), Image.BILINEAR) if s2 != 1 else im
            img.alpha_composite(im2, (int((W - im2.width) / 2), int(900 - im2.height / 2)))
            break
    ff.stdin.write(img.convert('RGB').tobytes())
    if f % 240 == 0: print('frame', f, '/', nf, flush=True)
ff.stdin.close(); ff.wait(); print('ok', OUTP)
