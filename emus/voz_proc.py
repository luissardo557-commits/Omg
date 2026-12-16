# Procesa una narración completa: recorta pausas largas, acelera, saca tiempos por palabra (faster-whisper)
# y los cortes de escena (primera palabra de cada escena).
# Uso: python3 voz_proc.py <entrada.wav 44.1k mono> <velocidad> <prefijo_salida>
#   -> <prefijo>.wav (con 1.3 s de cola), <prefijo>_words.json, <prefijo>_cuts.json
import sys, os, json, re, subprocess, unicodedata
import numpy as np, soundfile as sf

SRC, SPEED, OUT = sys.argv[1], float(sys.argv[2]), sys.argv[3]
SR = 44100; MAXP = 0.20; MINP = 0.26
# escena -> primeras palabras (normalizadas) con las que empieza
import importlib
G = importlib.import_module(os.environ.get('GUION', 'guion'))
_ANCHORS = [('F0', ''), ('F1', 'tu faro esta'), ('F2', 'en mil ochocientos'), ('F3', 'pero cada ano'), ('F4', 'como tu sueldo'),
           ('F5', 'y un dia'), ('F6', 'facil pones'), ('F7', 'pero las olas'), ('F8', 'entonces decides'), ('F9', 'pero es de'),
           ('F10', 'como galleta'), ('F11', 'por eso lo'), ('F12', 'y cien gatos'), ('F13', 'eso se llama'), ('F14', 'ahora como'),
           ('F15', 'le pones rieles'), ('F16', 'y para que'), ('F17', 'el primer dia'), ('F18', 'un dia bueno'), ('F19', 'en veintitres dias'),
           ('F20', 'no es cuento'), ('F21', 'etiqueta a ese'), ('F22', 'y si el')]
ANCHORS = getattr(G, 'ANCHORS', _ANCHORS)

a, sr = sf.read(SRC)
if a.ndim > 1: a = a.mean(1)
assert sr == SR
hop = 441; e = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
thr = max(0.006, 0.04 * np.percentile(e, 95)); sil = e < thr
pieces = []; last = 0.0; i = 0; n = len(sil)
while i < n:
    if sil[i]:
        j = i
        while j < n and sil[j]: j += 1
        dur = (j - i) * hop / SR
        if dur > MINP and i > 0 and j < n:
            a0 = i * hop / SR + MAXP / 2
            pieces.append(a[int(last * SR):int(a0 * SR)]); last = a0 + dur - MAXP
        i = j
    else: i += 1
pieces.append(a[int(last * SR):]); comp = np.concatenate(pieces)
tmp = OUT + '_comp.wav'; sf.write(tmp, comp.astype(np.float32), SR)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'atempo={SPEED}' if SPEED != 1 else 'anull', '-ar', str(SR), OUT + '_raw.wav'], check=True)
v, _ = sf.read(OUT + '_raw.wav'); v = v / np.max(np.abs(v)) * 0.9
END = round(len(v) / SR + 1.3, 2)
sf.write(OUT + '.wav', np.concatenate([v, np.zeros(int(1.3 * SR) + 10)])[:int(END * SR)].astype(np.float32), SR)

import scipy.signal as ss
from faster_whisper import WhisperModel
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
a16 = ss.resample_poly(v, 160, 441).astype(np.float32)
m = WhisperModel('small', compute_type='int8')
seg, _ = m.transcribe(a16, language='es', word_timestamps=True, initial_prompt=getattr(G, 'PROMPT', 'faro de Cape Hatteras, Carolina del Norte, gatos hidráulicos'))
words = [[round(x.start, 3), round(x.end, 3), x.word.strip()] for s in seg for x in s.words]
json.dump(words, open(OUT + '_words.json', 'w'), ensure_ascii=False)

def norm(w): return re.sub(r'[^a-zñ0-9 ]', '', unicodedata.normalize('NFKD', w.lower()).encode('ascii', 'ignore').decode())
# alinear el texto exacto del guion con los tiempos de whisper (whisper se equivoca en algunas palabras)
import difflib
FRASES = G.FRASES
script = ' '.join(FRASES).split()
wt = [norm(w[2]) for w in words]; st = [norm(w) for w in script]
T = [None] * len(script)
for blk in difflib.SequenceMatcher(None, st, wt, autojunk=False).get_matching_blocks():
    for j in range(blk.size): T[blk.a + j] = (words[blk.b + j][0], words[blk.b + j][1])
known = [i for i, x in enumerate(T) if x]
for i in range(len(T)):
    if T[i] is None:
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        t0 = T[lo][1] if lo is not None else 0.0; t1 = T[hi][0] if hi is not None else len(v) / SR
        a_ = lo if lo is not None else -1; b_ = hi if hi is not None else len(T)
        f0 = (i - a_ - 1) / (b_ - a_ - 1); f1 = (i - a_) / (b_ - a_ - 1)
        T[i] = (t0 + (t1 - t0) * f0, t0 + (t1 - t0) * f1)
words = [[round(float(T[i][0]), 3), round(float(T[i][1]), 3), script[i]] for i in range(len(script))]
json.dump(words, open(OUT + '_words.json', 'w'), ensure_ascii=False)
print('alineadas', len(known), 'de', len(script))
toks = [norm(w[2]) for w in words]
cuts = [[ANCHORS[0][0], 0.0]]; pos = 0
for k, ph in ANCHORS[1:]:
    p = ph.split(); found = None
    for i in range(pos, len(toks) - len(p) + 1):
        if all(toks[i + j] == p[j] for j in range(len(p))): found = i; break
    if found is None:
        for i in range(pos, len(toks)):
            if toks[i] == p[0]: found = i; break
    if found is None: raise SystemExit(f'no encuentro {k}: {ph}')
    cuts.append([k, round(float(max(cuts[-1][1] + 0.5, words[found][0] - 0.08)), 3)]); pos = found + 1
cuts.append(['END', END])
json.dump(cuts, open(OUT + '_cuts.json', 'w'))
print('END', END); print(cuts)
