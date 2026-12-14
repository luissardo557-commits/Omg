# Voz gratuita (Kokoro, em_alex, es-419) del video "El faro sobre rieles".
# Uso: python3 voz_kokoro.py <kokoro.onnx> <voices.bin> <salida.wav>
import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
import os, importlib
G = importlib.import_module(os.environ.get('GUION', 'guion')); FRASES = G.FRASES
SPEED = float(os.environ.get('KSPEED', '1.16')); GAP = float(os.environ.get('KGAP', '0.12'))

k = Kokoro(sys.argv[1], sys.argv[2]); out = []; sr = 24000
for i, txt in enumerate(FRASES):
    a, sr = k.create(txt, voice='em_alex', speed=SPEED, lang='es-419')
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + 600]
    out += [a, np.zeros(int((0.3 if txt.endswith("?") else GAP) * sr))]
    print(i, round(len(a) / sr, 2), txt)
v = np.concatenate(out); v = v / np.max(np.abs(v)) * 0.9
sf.write(sys.argv[3], v.astype(np.float32), sr); print('total', round(len(v) / sr, 2))
