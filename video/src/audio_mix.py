"""
Música de fondo instrumental navideña y efectos de sonido, 100% generados
por código (numpy), más el mezclado final con las voces de ElevenLabs.
"""
import os
import subprocess
import numpy as np

SR = 44100
AUDIO_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")


def _sine(freq, n, sr=SR, phase=0.0):
    t = np.arange(n) / sr
    return np.sin(2 * np.pi * freq * t + phase).astype(np.float32)


def _adsr(n, sr=SR, attack=0.05, release=0.3):
    env = np.ones(n, dtype=np.float32)
    a = int(attack * sr)
    r = int(release * sr)
    if a > 0:
        env[:a] *= np.linspace(0, 1, a, dtype=np.float32)
    if r > 0 and r < n:
        env[-r:] *= np.linspace(1, 0, r, dtype=np.float32)
    return env


NOTE_FREQS = {
    "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00,
    "A3": 220.00, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00,
    "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99,
    "A5": 880.00, "B5": 987.77,
}

CHORDS = [
    ["C3", "G3", "C4", "E4", "G4"],   # Cmaj
    ["A3", "E3", "A3", "C4", "E4"],   # Am
    ["F3", "C4", "F4", "A4"],         # Fmaj
    ["G3", "D4", "G4", "B4"],         # G
]


def pad_chord(notes, dur, sr=SR, amp=0.05):
    n = int(dur * sr)
    out = np.zeros(n, dtype=np.float32)
    for note in notes:
        f = NOTE_FREQS[note]
        tone = _sine(f, n, sr) + 0.35 * _sine(2 * f, n, sr) + 0.15 * _sine(3 * f, n, sr)
        out += tone / len(notes)
    env = _adsr(n, sr, attack=dur * 0.35, release=dur * 0.45)
    return out * env * amp


def bell_note(note, dur, sr=SR, amp=0.09):
    n = int(dur * sr)
    f = NOTE_FREQS[note]
    tone = _sine(f, n, sr) + 0.5 * _sine(2 * f, n, sr) + 0.25 * _sine(4.2 * f, n, sr)
    decay = np.exp(-np.arange(n) / sr * 2.2).astype(np.float32)
    env = _adsr(n, sr, attack=0.005, release=0.0) * decay
    return tone * env * amp


def build_background_music(total_dur, sr=SR):
    out = np.zeros(int(total_dur * sr), dtype=np.float32)
    seg = 15.0
    t = 0.0
    i = 0
    rng = np.random.default_rng(42)
    bell_scale = ["C5", "D5", "E5", "G5", "A5"]
    while t < total_dur:
        dur = min(seg, total_dur - t)
        chord = CHORDS[i % len(CHORDS)]
        pad = pad_chord(chord, dur, sr, amp=0.045)
        s0 = int(t * sr)
        out[s0:s0 + len(pad)] += pad

        # arpegio de campanitas suaves, esporádico
        tt = 0.0
        while tt < dur - 1.0:
            if rng.random() < 0.55:
                note = bell_scale[rng.integers(0, len(bell_scale))]
                b = bell_note(note, 1.3, sr, amp=0.05)
                bs0 = int((t + tt) * sr)
                end = min(len(out), bs0 + len(b))
                out[bs0:end] += b[: end - bs0]
            tt += 1.5
        t += dur
        i += 1

    fade_in = int(2.0 * sr)
    out[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    fade_out = int(3.0 * sr)
    out[-fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    return out


def sfx_phone_ring(sr=SR):
    pulses = []
    for _ in range(3):
        n = int(0.35 * sr)
        tone = _sine(950, n, sr) + 0.6 * _sine(1430, n, sr)
        env = _adsr(n, sr, attack=0.01, release=0.08)
        pulses.append(tone * env * 0.06)
        pulses.append(np.zeros(int(0.18 * sr), dtype=np.float32))
    return np.concatenate(pulses)


def sfx_message_ding(sr=SR):
    n = int(0.9 * sr)
    tone = _sine(1046.5, n, sr) + 0.5 * _sine(1568, n, sr)
    decay = np.exp(-np.arange(n) / sr * 3.2).astype(np.float32)
    return tone * decay * 0.07


def decode_mp3_to_float32(path, sr=SR):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le",
           "-ar", str(sr), "-ac", "1", "-"]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, check=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def build_duck_envelope(total_dur, scenes, sr=SR, low=0.35, smooth=0.5):
    n = int(total_dur * sr)
    env = np.ones(n, dtype=np.float32)
    for s in scenes:
        if s.get("audio"):
            a = int(s["t0"] * sr)
            b = int(s["t1"] * sr)
            env[a:b] = low
    k = int(smooth * sr)
    kernel = np.ones(k, dtype=np.float32) / k
    env = np.convolve(env, kernel, mode="same")
    return env


def build_final_mix(total_dur, scenes, out_path, sr=SR):
    n = int(total_dur * sr)
    master = np.zeros(n, dtype=np.float32)

    music = build_background_music(total_dur, sr)
    duck = build_duck_envelope(total_dur, scenes, sr)
    master += music[:n] * duck[:n]

    for s in scenes:
        if not s.get("audio"):
            continue
        path = os.path.join(AUDIO_DIR, s["audio"])
        clip = decode_mp3_to_float32(path, sr)
        start = s["t0"] + 0.3
        s0 = int(start * sr)
        end = min(n, s0 + len(clip))
        master[s0:end] += clip[: end - s0] * 1.0

    ring = sfx_phone_ring(sr)
    s0 = int(41.3 * sr)
    master[s0:s0 + len(ring)] += ring[: n - s0]

    ding = sfx_message_ding(sr)
    s0 = int(75.9 * sr)
    master[s0:s0 + len(ding)] += ding[: n - s0]

    peak = np.max(np.abs(master))
    if peak > 0.97:
        master = master * (0.97 / peak)

    from scipy.io import wavfile
    pcm16 = np.clip(master * 32767, -32768, 32767).astype(np.int16)
    wavfile.write(out_path, sr, pcm16)
    return out_path
