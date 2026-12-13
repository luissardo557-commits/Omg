# Voz gratuita (Kokoro, em_alex, es-419) del video "Puentes de raíces vivas".
# Uso: python3 voz_kokoro.py <kokoro.onnx> <voices.bin> <salida.wav>
import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from guion import FRASES

k = Kokoro(sys.argv[1], sys.argv[2]); out = []; sr = 24000
for i, txt in enumerate(FRASES):
    a, sr = k.create(txt, voice='em_alex', speed=1.12 if i else 1.05, lang='es-419')
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + 600]
    out += [a, np.zeros(int((0.35 if txt.endswith('?') else 0.18) * sr))]
    print(i, round(len(a) / sr, 2), txt)
v = np.concatenate(out); v = v / np.max(np.abs(v)) * 0.9
sf.write(sys.argv[3], v.astype(np.float32), sr); print('total', round(len(v) / sr, 2))
