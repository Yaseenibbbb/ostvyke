"""Gesundheitswächter demo — script, narration and timeline.

Every screen and every click below follows a real prototype connection read from the
Figma file (raw/interactions.json). Rects are in Figma frame coordinates (390 x 844).

    .venv/bin/python build/script.py   ->  build/timeline.json, build/narration.wav, SRT
"""
import hashlib, json, os, re, subprocess, wave

ROOT = os.path.dirname(os.path.abspath(__file__))
PIPER = os.path.join(ROOT, '..', '.venv', 'bin', 'piper')
VOICE = os.path.join(ROOT, '..', 'voices', 'de_DE-thorsten-high.onnx')
PITCH = 1.0  # no pitch change (the female version used Kerstin at +2 semitones)
CACHE = os.path.join(ROOT, 'tts'); os.makedirs(CACHE, exist_ok=True)
SR = 22050

F = {  # Figma frame ids
    '01A': '4:84', '01B': '4:106', '01C': '4:128', '01D': '4:171',
    '02A': '64:1858', '02B': '51:1279', '02E': '60:1731', '02D60': '14:521', '02Dleer': '99:227',
    '06': '22:762', '06A': '32:840', '06-30': '42:1039', '06-60': '42:1154', '06B-t60': '137:1155', '06-P120': '60:1607',
    '04': '22:609', '05A': '22:653', '05B': '22:675', '03': '15:565',
}
R = {  # click targets (x, y, w, h) per source frame -> destination, from the prototype wiring
    'trinken': (24, 403, 342, 86), 'pause': (24, 507, 342, 86), 'weiter': (64, 695, 263, 54),
    'einst': (64, 635, 263, 54), 'fokus': (64, 695, 263, 54), 'demo': (64, 754, 263, 54),
    'dd_trink': (62, 447, 268, 36), 'opt30': (62, 485, 268, 36), 'opt60': (62, 523, 268, 36),
    'dd_pause': (62, 584, 268, 36), 'opt120': (61, 589, 268, 36), 'speichern': (63, 653, 263, 54),
    'erledigt': (64, 635, 263, 54), 'in5': (64, 695, 263, 54), 'beenden': (64, 695, 263, 54),
}

def tts_text(s):
    s = s.replace('In 5 Min. erinnern', 'In fünf Minuten erinnern').replace('Trinkerinnerung', 'Trink-Erinnerung').replace('Erinnerungsbildschirm', 'Erinnerungs-Bildschirm').replace('Schaltfläche', 'Schalt-Fläche').replace('Klick auf', 'Klick, auf').replace('Pausenintervall', 'Pausen-Intervall')
    s = s.replace('App-Konzept', 'Äpp-Konzept').replace(' App ', ' Äpp ')
    s = re.sub(r'(\d+) → (\d+)', r'\1 auf \2', s)
    return s.replace('‚', '').replace('‘', '')

def synth(text):
    t = tts_text(text)
    key = hashlib.sha1((VOICE + str(PITCH) + t).encode()).hexdigest()[:16]
    p = os.path.join(CACHE, key + '.wav')
    if not os.path.exists(p):
        raw = p + '.raw.wav'
        subprocess.run([PIPER, '-m', VOICE, '-f', raw, '--length-scale', '1.04', '--sentence-silence', '0'], input=t.encode(), check=True, capture_output=True)
        af = ['-af', f'rubberband=pitch={PITCH}:formant=preserved'] if PITCH != 1.0 else []
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw, *af, '-ar', str(SR), '-ac', '1', p], check=True)
        os.remove(raw)
    w = wave.open(p); d = w.getnframes() / w.getframerate(); w.close()
    return p, d

# ---------------------------------------------------------------- scenes
# a beat = one narration sentence; 'do' = actions at seconds after the beat starts
# ('click', target, dest_frame) moves the cursor there (0.75 s), clicks, switches screen
# ('point', target) moves the cursor to rest on an element; ('key', text) adds a caption bullet
SCENES = [
 dict(id='intro', num='', title='Gesundheitswächter', sub='Interaktiver Lo-Fi-Prototyp', screen='01A', beats=[
   dict(say='Dieses Video demonstriert den interaktiven Lo-Fi-Prototyp der Anwendung.'),
   dict(say='Der Gesundheitswächter ist ein mobiles App-Konzept, das Menschen während konzentrierter Arbeits- und Lernphasen dabei unterstützen soll, das Trinken und kurze Pausen nicht zu vergessen.'),
   dict(say='Im Mittelpunkt stehen individuell einstellbare Erinnerungen und die selbstbestimmte Kontrolle über Unterbrechungen.'),
 ]),
 dict(id='setup', num='01', title='Erinnerungen einrichten', desc='Trinken und kurze Pausen können unabhängig voneinander ausgewählt werden.', screen='01A', beats=[
   dict(say='Beim ersten Start können Nutzerinnen und Nutzer entscheiden, welche Erinnerungen sie verwenden möchten.', do=[(0.4, 'point', 'trinken')]),
   dict(say='Zur Auswahl stehen Trinkerinnerungen und Erinnerungen an kurze Pausen.', do=[(0.2, 'key', 'Individuelle Auswahl beim ersten Start')]),
   dict(say='Beide Arten lassen sich unabhängig voneinander an- und abwählen.', do=[(0.2, 'click', 'pause', '01B'), (1.5, 'click', 'pause', '01A'), (2.8, 'click', 'trinken', '01C'), (4.1, 'click', 'trinken', '01A')], min=5.6),
   dict(say='Standardmäßig ist ein Intervall von 60 Minuten für das Trinken und 90 Minuten für kurze Pausen vorgesehen.', do=[(0.3, 'key', 'Trinken: alle 60 Minuten'), (2.6, 'key', 'Kurze Pausen: alle 90 Minuten')]),
   dict(say='Für diese Demonstration bleiben beide Erinnerungsarten aktiviert.'),
   dict(say='Nach dem Klick auf ‚Weiter‘ erscheint die Startseite.', do=[(0.3, 'click', 'weiter', '02A')]),
   dict(say='Dort sind die gewählten Erinnerungen und ihre Intervalle auf einen Blick sichtbar.', min=4.0),
 ]),
 dict(id='settings', num='02', title='Erinnerungsintervalle anpassen', desc='Die Intervalle lassen sich an persönliche Arbeits- und Lerngewohnheiten anpassen.', screen='02A', beats=[
   dict(say='Über die Einstellungen können die Zeitintervalle an persönliche Arbeits- und Lerngewohnheiten angepasst werden.', do=[(0.8, 'click', 'einst', '06')]),
   dict(say='Für das Trinken stehen 30, 60 und 90 Minuten zur Auswahl.', do=[(0.2, 'click', 'dd_trink', '06A')]),
   dict(say='Im Beispiel wird das Intervall für das Trinken auf 30 Minuten geändert und gespeichert.', do=[(0.3, 'key', 'Trinken: 60 → 30 Minuten'), (0.6, 'click', 'opt30', '06-30'), (2.9, 'click', 'speichern', '02B')], min=4.6),
   dict(say='Auf der Startseite wird nun das neue Intervall für das Trinken von 30 Minuten angezeigt.', min=4.2),
   dict(say='Im Prototyp ist jede Intervalländerung als eigener Ablauf umgesetzt. Das Pausenintervall wird deshalb erneut ausgehend von der Startseite mit den Standardwerten gezeigt.', do=[(0.2, 'restart', '02A', 'Erneuter Start · Startseite mit Standardwerten')]),
   dict(say='Die Pausenerinnerungen können auf 60, 90 oder 120 Minuten eingestellt werden.', do=[(0.2, 'click', 'einst', '06'), (1.8, 'click', 'dd_trink', '06A'), (3.2, 'click', 'opt60', '06-60')], min=4.6),
   dict(say='Das Intervall für das Trinken bleibt bei 60 Minuten. Das Pausenintervall wird auf 120 Minuten geändert und gespeichert.', do=[(0.3, 'click', 'dd_pause', '06B-t60'), (0.4, 'key', 'Kurze Pausen: 90 → 120 Minuten'), (2.4, 'click', 'opt120', '06-P120'), (4.6, 'click', 'speichern', '02E'), (4.7, 'key', 'Änderungen speichern')], min=6.4),
   dict(say='Nach dem Speichern zeigt die Startseite das neue Intervall für kurze Pausen von 120 Minuten.', min=4.0),
   dict(say='So können Nutzerinnen und Nutzer selbst bestimmen, wie häufig sie erinnert werden möchten.'),
 ]),
 dict(id='postpone', num='03', title='Trinkerinnerung verschieben', desc='Passt eine Unterbrechung gerade nicht, lässt sich der Hinweis verschieben.', screen='02A', restart='Ausgangspunkt · Startseite', beats=[
   dict(say='Der Gesundheitswächter bietet zwei Möglichkeiten, auf eine Trinkerinnerung zu reagieren.', do=[(0.6, 'point', 'demo')]),
   dict(say='Wenn eine Unterbrechung gerade ungünstig ist, kann der Hinweis kurzfristig verschoben werden.'),
   dict(say='Im Prototyp wird die Erinnerung über die Schaltfläche ‚Demo: Trinkerinnerung anzeigen‘ geöffnet.', do=[(0.2, 'key', 'Erinnerung im Prototyp manuell demonstrieren'), (0.7, 'click', 'demo', '04')], min=4.6),
   dict(say='Hier wird die Option ‚In 5 Min. erinnern‘ gewählt.', do=[(0.2, 'key', 'Option: In 5 Min. erinnern'), (0.5, 'click', 'in5', '05B')], min=3.0),
   dict(say='Anschließend erscheint eine Bestätigung der gewählten Aktion.', do=[(0.3, 'key', 'Bestätigung der Auswahl')], min=3.6),
   dict(say='Diese Funktion soll mehr Flexibilität ermöglichen, ohne die Nutzerinnen und Nutzer zu einer sofortigen Unterbrechung zu zwingen.'),
 ]),
 dict(id='done', num='04', title='Erinnerung bestätigen', desc='Eine Trinkerinnerung kann direkt als erledigt markiert werden.', screen='02A', restart='Ausgangspunkt · Startseite', beats=[
   dict(say='Alternativ kann die Trinkerinnerung direkt als erledigt markiert werden.', do=[(0.6, 'point', 'demo')]),
   dict(say='Dazu wird die Erinnerung erneut geöffnet und die Option ‚Erledigt‘ gewählt.', do=[(0.4, 'click', 'demo', '04'), (2.6, 'key', 'Option: Erledigt'), (3.3, 'click', 'erledigt', '05A')], min=5.0),
   dict(say='Die erfolgreiche Auswahl wird durch eine Bestätigung dargestellt.', do=[(0.3, 'key', 'Direktes Feedback nach der Aktion')], min=3.6),
   dict(say='Mit den beiden Optionen ‚Erledigt‘ und ‚In 5 Min. erinnern‘ bietet die App eine einfache Möglichkeit, situationsabhängig auf eine Erinnerung zu reagieren.'),
 ]),
 dict(id='focus', num='05', title='Ungestört arbeiten im Fokusmodus', desc='Der Fokusmodus wird manuell gestartet und beendet.', screen='02A', restart='Ausgangspunkt · Startseite', beats=[
   dict(say='Ein weiteres zentrales Element ist der manuell steuerbare Fokusmodus.', do=[(0.6, 'point', 'fokus')]),
   dict(say='Er ist für Situationen gedacht, in denen Nutzerinnen und Nutzer ohne Störungen arbeiten oder lernen möchten.'),
   dict(say='Über die Startseite kann der Fokusmodus aktiviert werden.', do=[(0.2, 'key', 'Manuell aktivieren'), (0.6, 'click', 'fokus', '03')], min=3.6),
   dict(say='Während der Fokusphase werden die regulären Erinnerungen auf der Oberfläche als zurückgestellt angezeigt.', do=[(0.4, 'key', 'Erinnerungen während der Fokusphase zurückgestellt'), (0.6, 'point', 'trinken'), (2.8, 'point', 'pause')], min=5.6),
   dict(say='Die Nutzerinnen und Nutzer können selbst entscheiden, wann sie den Fokusmodus wieder verlassen möchten.', do=[(1.0, 'point', 'beenden')]),
   dict(say='Mit ‚Fokusmodus beenden‘ kehrt die App zur regulären Startseite zurück.', do=[(0.2, 'key', 'Jederzeit manuell beenden'), (0.6, 'click', 'beenden', '02D60')], min=4.4),
 ]),
 dict(id='alt', num='06', title='Alternative Einrichtung', desc='Die Einrichtung lässt sich auch ganz ohne Erinnerungen abschließen.', screen='01A', restart='Neustart · Ersteinrichtung', beats=[
   dict(say='Bei der Ersteinrichtung besteht außerdem die Möglichkeit, keine Erinnerungen auszuwählen.', do=[(0.8, 'click', 'trinken', '01C'), (2.4, 'click', 'pause', '01D')], min=4.2),
   dict(say='In diesem Fall kann die Einrichtung ohne aktive Erinnerungsarten abgeschlossen werden.', do=[(0.2, 'key', 'Auch ohne Erinnerungen fortfahren'), (1.0, 'click', 'weiter', '02Dleer')]),
   dict(say='Die Startseite zeigt anschließend einen entsprechenden Leerzustand.', do=[(0.3, 'key', 'Startseite ohne aktive Erinnerungen')], min=3.6),
   dict(say='Damit wird deutlich, dass die Verwendung der Erinnerungen eine bewusste Entscheidung während der Ersteinrichtung ist.'),
 ]),
 dict(id='summary', num='', title='Zusammenfassung', screen=None, beats=[
   dict(say='Zusammenfassend zeigt der Lo-Fi-Prototyp vier zentrale Interaktionsbereiche: die Auswahl von Erinnerungen, individuell einstellbare Zeitintervalle, das Bestätigen oder Verschieben von Trinkerinnerungen sowie einen manuell aktivierbaren Fokusmodus.'),
   dict(say='Alle Interaktionen sind in Figma als klickbare Verbindungen umgesetzt.'),
   dict(say='Automatische Benachrichtigungen und zeitgesteuerte Abläufe werden in dieser Prototypversion noch nicht technisch ausgeführt.'),
   dict(say='Der Prototyp dient dazu, zentrale Bedienabläufe und das zugrunde liegende UX-Konzept nachvollziehbar darzustellen.'),
 ]),
]

GAP = 0.45        # silence after each sentence
SCENE_GAP = 1.1   # breathing room + transition between scenes
LEAD = 0.9        # first sentence starts after the scene title is in
MOVE = 0.75       # cursor travel time before a click

def centre(r): return (r[0] + r[2] / 2, r[1] + r[3] / 2)

def build():
    t = 1.2  # opening title fades in first
    tl = dict(scenes=[], screens=[], cursor=[], clicks=[], keys=[], restarts=[], speech=[], fps=30)
    screen = None; cur = (300, 900)
    for si, sc in enumerate(SCENES):
        s0 = t
        sd = dict(id=sc['id'], num=sc['num'], title=sc['title'], sub=sc.get('sub'), desc=sc.get('desc'), t0=s0)
        if sc.get('screen') and sc['screen'] != screen:
            tl['screens'].append(dict(t=s0 - (0.0 if si else 1.2), f=F[sc['screen']], cut='fade' if si else 'none')); screen = sc['screen']
            if sc.get('restart'): tl['restarts'].append(dict(t=s0 + 0.2, text=sc['restart']))
        t = s0 + LEAD
        for b in sc['beats']:
            p, d = synth(b['say'])
            tl['speech'].append(dict(t=t, d=d, wav=os.path.relpath(p, ROOT), text=b['say'], scene=sc['id']))
            end = t + d
            for a in b.get('do', []):
                at = t + a[0]
                if a[1] == 'key':
                    tl['keys'].append(dict(t=at, text=a[2], scene=sc['id']))
                elif a[1] == 'point':
                    tgt = centre(R[a[2]]); tl['cursor'].append(dict(t0=at, t1=at + MOVE, a=cur, b=tgt)); cur = tgt; end = max(end, at + MOVE)
                elif a[1] == 'click':
                    tgt = centre(R[a[2]])
                    tl['cursor'].append(dict(t0=at, t1=at + MOVE, a=cur, b=tgt)); cur = tgt
                    tc = at + MOVE + 0.05
                    tl['clicks'].append(dict(t=tc, x=tgt[0], y=tgt[1], rect=R[a[2]], src=screen, dest=a[3]))
                    tl['screens'].append(dict(t=tc + 0.12, f=F[a[3]], cut='none')); screen = a[3]
                    end = max(end, tc + 1.0)
                elif a[1] == 'restart':
                    tl['screens'].append(dict(t=at, f=F[a[2]], cut='fade')); screen = a[2]
                    tl['restarts'].append(dict(t=at, text=a[3]))
            t = max(end, t + b.get('min', 0)) + GAP
        sd['t1'] = t + SCENE_GAP * 0.5
        tl['scenes'].append(sd)
        t += SCENE_GAP
    tl['duration'] = t + 4.5  # hold on the closing card
    tl['frames'] = {k: v.replace(':', '-') for k, v in F.items()}
    json.dump(tl, open(os.path.join(ROOT, 'timeline.json'), 'w'), ensure_ascii=False, indent=1)

    # narration track (sample-accurate placement)
    n = int(tl['duration'] * SR); buf = bytearray(n * 2)
    for s in tl['speech']:
        w = wave.open(os.path.join(ROOT, s['wav'])); assert w.getframerate() == SR
        data = w.readframes(w.getnframes()); i0 = int(s['t'] * SR) * 2
        buf[i0:i0 + len(data)] = data[:max(0, len(buf) - i0)]
    o = wave.open(os.path.join(ROOT, 'narration.wav'), 'wb'); o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes(bytes(buf)); o.close()

    # subtitles = exactly the spoken sentences
    def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f'{h:02}:{m:02}:{int(s):02},{int(round((s % 1) * 1000)) % 1000:03}'
    with open(os.path.join(ROOT, 'Gesundheitswaechter_Demo_Untertitel.srt'), 'w', encoding='utf-8') as f:
        for i, s in enumerate(tl['speech'], 1):
            f.write(f"{i}\n{ts(s['t'])} --> {ts(s['t'] + s['d'] + 0.2)}\n{s['text']}\n\n")
    print(f"duration {tl['duration']:.1f}s  ({int(tl['duration'] // 60)}:{tl['duration'] % 60:04.1f})  sentences {len(tl['speech'])}  clicks {len(tl['clicks'])}")
    for sd in tl['scenes']: print(f"  {sd['id']:9s} {sd['t0']:6.1f} - {sd['t1']:6.1f}")

if __name__ == '__main__':
    build()
