"""Writes the melody as text and gets the vocal tracks AND the chart from the same data, so they can never drift.
    from chromatic import Voice; from score import Score
    s = Score(voice, bpm=180, bars=70)
    s.sing('opponent', 4, 'a.59/1 den.59/1 tro.64/2! de.62/1 mi.64/1 ca.71/2! sa.69/2 pe.67/2! rro.71>76/4!~ |')
    s.sing('player', 8, 'ya.76/t! ya.72/t ya.67/t -/4 guey.72>67/8~ |', formant=1.05)
    s.tracks['player']                  # stereo numpy, 44.1 kHz: compress it and export it as Voices-<id>.ogg
    s.chart('hard')                     # list of notes for the chart JSON (player 0-3, opponent 4-7)
Notation: syllable.note[>slide to]/sixteenths[flags]. Notes are MIDI numbers (60 = C4), `t` is a triplet eighth, `-` a rest, `|` checks
that the bar adds up. Flags: ! accent, ~ vibrato, ^ staccato, * breaking voice, v soft."""
import re
import numpy as np
SR = 44100; T = re.compile(r'(\w+|-)(?:\.(\d+)(?:>(\d+))?)?/([\dt.]+)([!~^*v]*)$')
class Score:
    def __init__(s, voice, bpm, bars, tail=2., center=None):
        s.v = voice; s.step = 60 / bpm / 4; s.n = int((bars * 16 * s.step + tail) * SR); s.tracks = {}; s.notes = []; s.center = center or {}; s.rng = np.random.default_rng(3)
    def put(s, who, t, y, pan=0., gain=1.):
        b = s.tracks.setdefault(who, np.zeros((s.n, 2))); i = int(t * SR); y = y[max(-i, 0):]; i = max(i, 0); e = min(i + len(y), s.n); a = (pan + 1) * np.pi / 4
        if e > i: b[i:e] += y[:e - i, None] * np.array([np.cos(a), np.sin(a)]) * 1.414 * gain
    def sing(s, who, bar, text, at=0., transpose=0, formant=1., drive=0., gain=1., choir=None, chart=True):
        """choir: interval in semitones of a quieter harmony on both sides (try -5 or -4)"""
        p = bar * 16 + at; prev = None
        for tk in text.split():
            if tk == '|':
                if abs(p / 16 - round(p / 16)) > 1e-6: raise ValueError(f'bar {bar}: "{text[:50]}..." ends at sixteenth {p - bar * 16:.2f}')
                continue
            m = T.match(tk)
            if not m: raise ValueError(f'bar {bar}: cannot read "{tk}"')
            n, k, to, d, fl = m.groups(); d = 4 / 3 if d == 't' else float(d)
            if n != '-':
                k = int(k) + transpose; to = int(to) + transpose if to else None; L = d * s.step * (.5 if '^' in fl else .98 if to or d >= 3 else .92); on = abs(p % 4) < .01
                g = (1.16 if '!' in fl else .72 if 'v' in fl else 1.04 if on else .9) * s.rng.uniform(.95, 1.04) * gain                     # accents: nobody sings every note equally loud
                y = s.v.sing(n, k, L, to=to, prev=k - 2 if '!' in fl else prev, vib=.55 if '~' in fl else .22, formant=formant * s.rng.uniform(.985, 1.02), drive=.75 if '*' in fl else drive); s.put(who, p * s.step - s.v.lead, y, 0, g)
                if choir is not None:
                    for iv, pan, f in ((choir, -.75, 1.06), (choir - 12, .75, .93)): y = s.v.sing(n, k + iv, L, to=to + iv if to else None, vib=.3, formant=f * formant); s.put(who, p * s.step - s.v.lead + .008, y, pan, .3 * gain)
                if chart: s.notes.append((who, p, d, k, fl, to is not None))
                prev = to or k
            else: prev = None
            p += d
    def lanes(s, L):
        """the contour decides; fast repeated notes become trills, never two sixteenths in the same lane"""
        o = []; ln = 1; prev = None; rep = False; mid = np.median([n[3] for n in L])
        for who, p, d, k, fl, sl in L:
            if prev is None or p - prev[0] >= 5: ln = int(np.clip(round((k - mid) / 4 + 1.5), 0, 3)); rep = False
            elif k == prev[1]:
                if p - prev[0] < 1.6: ln = o[-2] if rep and len(o) > 1 and o[-2] != ln else (ln + 1 if ln < 2 else ln - 1); rep = True
            else:
                far = abs(k - prev[1]) >= 5; a = ln + (2 if far else 1) * (1 if k > prev[1] else -1); rep = False
                if a > 3: a = 1 if far else 2 if ln == 3 else 3
                if a < 0: a = 2 if far else 1 if ln == 0 else 0
                ln = a
            o.append(ln); prev = (p, k)
        return o
    def chart(s, difficulty='hard', player='player', opponent='opponent', doubles=True):
        ms = s.step * 1000; R = []
        for who, base in ((player, 0), (opponent, 4)):
            L = sorted([n for n in s.notes if n[0] == who], key=lambda n: n[1])
            if not L: continue
            K = []; last = -99
            for (w, p, d, k, fl, sl), ln in zip(L, s.lanes(L)):
                if base == 0 and difficulty != 'hard':
                    g = p - last; even = abs(p % 2) < .01 or abs(p % 1) > .01
                    if difficulty == 'normal' and (g < 1.9 or not even) and not ('!' in fl and g > 1.9): continue
                    if difficulty == 'easy' and not ((abs(p % 4) < .01 or d >= 4) and g >= 3.9): continue
                K.append([p * ms, ln, (d - 1.3) * ms if d >= 4 or d >= 3 and (sl or '~' in fl) else 0, '!' in fl and d >= 2]); last = p
            if base == 0 and difficulty == 'hard' and doubles:                         # doubles on accents, only where the finger is free
                X = []
                for t, ln, l, acc in K:
                    for c in ((ln + 2) % 4, (ln + 1) % 4, (ln + 3) % 4) if acc else ():
                        if all(t - (q[0] + q[2]) > 160 or q[0] - t > 160 for q in K + X if q[1] == c): X.append([t, c, 0, False]); break
                K += X
            R += [dict(t=round(t, 3), d=ln + base, l=round(l, 3)) for t, ln, l, _ in K]
        return sorted(R, key=lambda n: (n['t'], n['d']))
