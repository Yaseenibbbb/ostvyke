import sys, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
for p in sys.argv[1:]:
    a = np.fromfile(p, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language='de', beam_size=5)
    print(p, '=>', ' '.join(s.text.strip() for s in segs))
