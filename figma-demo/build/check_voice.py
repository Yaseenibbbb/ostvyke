# transcribe each narration sentence and score it against the script (word overlap)
import json, os, re, subprocess, numpy as np, difflib
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(ROOT, 'timeline.json')))
m = WhisperModel('small', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r'[^a-zäöüß0-9 ]', ' ', s.lower()).split()
bad = 0
for s in tl['speech']:
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', os.path.join(ROOT, s['wav']), '-ar', '16000', '-ac', '1', '-f', 's16le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    heard = ' '.join(x.text.strip() for x in m.transcribe(a, language='de', beam_size=5)[0])
    r = difflib.SequenceMatcher(None, norm(s['text']), norm(heard)).ratio()
    flag = '  <-- CHECK' if r < 0.85 else ''
    bad += r < 0.85
    print(f"{r:.2f} | {s['text'][:70]}\n     | {heard[:90]}{flag}")
print('sentences below 0.85:', bad, 'of', len(tl['speech']))
