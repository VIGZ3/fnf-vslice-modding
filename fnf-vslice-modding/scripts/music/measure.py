#!/usr/bin/env python3
"""Numbers instead of opinions: how hard is a chart and how varied is a melody, next to the official songs.
Usage: python3 measure.py mymod/data/songs/x/x-chart.json [...]        V-Slice charts (needs the -metadata.json next to it)
       python3 measure.py song-hard.json                              old/Psych charts
       python3 measure.py project.flp                                 FL Studio projects: tempo, plugins and every melodic channel
Typical official values are at the end of the output."""
import collections, json, os, struct, sys
import numpy as np
def show(L, bpm, name):
    L = sorted(L); t = np.array([n[0] for n in L]) / 1000
    if len(t) < 10: return print(f'{name}: too few notes')
    b = 60 / bpm; d = np.diff(np.unique(np.round(t, 3))); act = d[d < 2 * b]; peak = max(((t >= s) & (t < s + 1)).sum() for s in np.arange(t[0], t[-1], .25)); four = max(((t >= s) & (t < s + 4)).sum() / 4 for s in np.arange(t[0], t[-1], .5)); q = np.round(d / b * 24).astype(int); last = {}; g = []
    for ms, l, h in L: g += [ms - last[l]] if l in last else []; last[l] = ms + h
    print(f'{name:28} {bpm:.0f} bpm · {len(L)} notes · {len(L) / (t[-1] - t[0]):.1f}/s, best second {peak}, best 4 s {four:.1f}/s · sixteenths {(act / b < .3).mean():.0%} · triplets {((q % 6 != 0) & (q < 48)).mean():.0%} · doubles {1 - len(np.unique(np.round(t, 3))) / len(L):.0%} · holds {np.mean([n[2] > 0 for n in L]):.0%} · rhythms {len(set(q[q < 96]))} · tightest same-lane gap {min(g, default=0):.0f} ms')
def flp(p):
    b = open(p, 'rb').read(); assert b[:4] == b'FLhd', 'not an .flp'; ppq = struct.unpack('<H', b[12:14])[0]; i = b.index(b'FLdt') + 8; pat = 0; ch = None; N = collections.defaultdict(list); name = {}; plug = []; bpm = None
    txt = lambda v: (v.decode('utf-16-le', 'replace') if v[1:2] == b'\0' else v.decode('latin1')).rstrip('\0')
    while i < len(b):
        e = b[i]; i += 1
        if e < 192: k = 1 if e < 64 else 2 if e < 128 else 4; v = int.from_bytes(b[i:i + k], 'little'); i += k
        else:
            k = s = 0
            while True:
                c = b[i]; i += 1; k |= (c & 127) << s; s += 7
                if not c & 128: break
            v = b[i:i + k]; i += k
        if e == 65: pat = v
        elif e == 64: ch = v
        elif e == 156: bpm = v / 1000
        elif e == 66 and not bpm: bpm = v
        elif e in (192, 203) and ch is not None: name.setdefault(ch, txt(v))
        elif e == 201: plug.append(txt(v))
        elif e == 224:
            for q in range(0, len(v) - 23, 24): pos, fl, c, ln, key, _, _, _, _, _, _, vel, _, _ = struct.unpack('<IHHIHHBBBBBBBB', v[q:q + 24]); N[c].append((pat, pos / ppq, ln / ppq, key, vel, bool(fl & 8)))
    print(f'{os.path.basename(p)}: {bpm} bpm · ' + ', '.join(k for k, _ in collections.Counter(q for q in plug if q).most_common(12)))
    for c, L in sorted(N.items(), key=lambda q: -len(q[1])):
        M = sorted(n for n in L if not n[5]); key = np.array([n[3] for n in M]); d = [b[1] - a[1] for a, b in zip(M, M[1:]) if a[0] == b[0] and b[1] > a[1]]
        if len(M) < 40 or not d: continue
        iv = abs(np.diff(key)); print(f'   {name.get(c, c)!s:32.32} {len(M):4} notes · slides {1 - len(M) / len(L):.0%} · range {np.ptp(key)} · repeats {(iv == 0).mean():.0%}, steps {((iv > 0) & (iv <= 2)).mean():.0%}, leaps of a fifth or more {(iv >= 7).mean():.0%} · rhythms {len(set(np.round(d, 2)))} · velocity range {np.ptp([n[4] for n in M])}')
for f in sys.argv[1:]:
    if f.endswith('.flp'): flp(f); continue
    c = json.load(open(f, encoding='utf-8'))
    if 'song' in c and isinstance(c['song'], dict): c = c['song']; show([(n[0], n[1] % 4, n[2]) for s in c['notes'] for n in s['sectionNotes'] if (n[1] < 4) == bool(s['mustHitSection'])], c['bpm'], os.path.basename(f)); continue
    bpm = json.load(open(f.replace('-chart', '-metadata'), encoding='utf-8'))['timeChanges'][0]['bpm']
    for k, n in c['notes'].items(): show([(x['t'], x['d'], x.get('l', 0)) for x in n if x['d'] < 4], bpm, k)
print("Official songs, player's side: Hard 2.5-4 notes/s, best second 6-11 · Erect and Nightmare 3.5-7/s, best second 8-15, sixteenths 30-90%, doubles 0-7% (Pico mixes 8-15%)")
