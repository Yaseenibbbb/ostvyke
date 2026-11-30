# Audition German Piper voices: median pitch (F0) + Whisper intelligibility on a test passage.
import json, os, re, subprocess, sys, wave, difflib, numpy as np
from piper import PiperVoice
from piper.config import SynthesisConfig
OUT = sys.argv[1]
TEXT = ("Der Gesundheitswächter ist ein mobiles App-Konzept, das Menschen während konzentrierter Arbeits- und Lernphasen unterstützt. "
        "Ich wähle die Option In fünf Minuten erinnern. Anschließend erscheint eine Bestätigung der gewählten Aktion.")
SHORT = "Über die Startseite kann der Fokusmodus aktiviert werden."
def f0(a, sr):
    fr = int(0.04 * sr); hop = fr // 2; vals = []
    for i in range(0, len(a) - fr, hop):
        x = a[i:i + fr]; x = x - x.mean()
        if np.sqrt((x ** 2).mean()) < 0.02: continue
        c = np.correlate(x, x, 'full')[fr - 1:]
        lo, hi = int(sr / 400), int(sr / 70)
        k = lo + np.argmax(c[lo:hi])
        if c[k] > 0.35 * c[0]: vals.append(sr / k)
    return float(np.median(vals)) if vals else 0
def synth(model, text, spk=None, path=None):
    v = VOICES.setdefault(model, PiperVoice.load(f'voices/{model}.onnx'))
    with wave.open(path, 'wb') as w:
        v.synthesize_wav(text, w, syn_config=SynthesisConfig(speaker_id=spk, length_scale=1.04))
    w = wave.open(path); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    return a, sr
VOICES = {}
cands = [('de_DE-kerstin-medium', None), ('de_DE-ramona-low', None), ('de_DE-eva_k-x_low', None), ('de_DE-kerstin-low', None)]
# screen all MLS speakers by pitch on a short line, keep the clearly female ones
mls = json.load(open('voices/de_DE-mls-medium.onnx.json'))['speaker_id_map']
pitch = []
for name, sid in mls.items():
    a, sr = synth('de_DE-mls-medium', SHORT, sid, f'{OUT}/mls_{sid}.wav'); pitch.append((f0(a, sr), name, sid))
fem = sorted([p for p in pitch if p[0] > 185], reverse=True)
print('MLS speakers', len(pitch), 'female-pitched', len(fem))
cands += [('de_DE-mls-medium', sid) for _, _, sid in fem[:14]]
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r'[^a-zäöüß0-9 ]', ' ', s.lower().replace('5', 'fünf')).split()
res = []
for model, sid in cands:
    p = f'{OUT}/{model}_{sid}.wav'; a, sr = synth(model, TEXT, sid, p)
    a16 = np.interp(np.arange(0, len(a), sr / 16000), np.arange(len(a)), a).astype(np.float32)
    heard = ' '.join(s.text.strip() for s in m.transcribe(a16, language='de', beam_size=5)[0])
    r = difflib.SequenceMatcher(None, norm(TEXT), norm(heard)).ratio()
    res.append((r, f0(a, sr), model, sid, sr, heard))
for r, hz, model, sid, sr, heard in sorted(res, reverse=True):
    print(f'{r:.3f}  {hz:5.0f} Hz  {sr}Hz  {model} {sid if sid is not None else ""}\n        {heard[:110]}')
