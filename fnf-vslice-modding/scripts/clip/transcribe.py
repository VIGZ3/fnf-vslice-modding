#!/usr/bin/env python3
"""What is said and when, word by word.  Usage: python3 transcribe.py clip.mp4 [start end] [--lang es]
Pieces of up to 30 s; short ones (2-10 s) are more accurate. It also works to check that a tuned phrase is still understood."""
import argparse, json, subprocess
import numpy as np
from scipy.signal import medfilt
from models import path, session
ap = argparse.ArgumentParser(); ap.add_argument('clip'); ap.add_argument('start', type=float, nargs='?', default=0.); ap.add_argument('end', type=float, nargs='?', default=30.); ap.add_argument('--lang', default='es'); A = ap.parse_args(); t0, t1 = A.start, min(A.end, A.start + 30)
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0), '-i', A.clip, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); x = np.pad(x, (0, 480000))[:480000]
f = np.linspace(0, 8000, 201); m = np.linspace(0, 15 + np.log(8) / (np.log(6.4) / 27), 82); p = np.where(m < 15, m * 200 / 3, 1000 * np.exp((m - 15) * np.log(6.4) / 27)); d = np.diff(p); r = p[:, None] - f[None]
mel = np.maximum(0, np.minimum(-r[:-2] / d[:-1, None], r[2:] / d[1:, None])) * (2 / (p[2:] - p[:-2]))[:, None]; y = np.pad(x, 200, mode='reflect'); w = np.hanning(401)[:-1]
S = np.log10(np.maximum(mel @ np.abs(np.stack([np.fft.rfft(y[i * 160:i * 160 + 400] * w) for i in range(3000)], 1)) ** 2, 1e-10)); S = ((np.maximum(S, S.max() - 8) + 4) / 4).astype(np.float32)[None]
enc, dec = session('enc.onnx'), session('dec.onnx'); H = enc.run(None, {enc.get_inputs()[0].name: S})[0]; tk = json.load(open(path('tok.json'))); inv = {v: k for k, v in tk['model']['vocab'].items()}; sp = {a['content']: a['id'] for a in tk['added_tokens']}; g = json.load(open(path('gen.json')))
ids = [sp[k] for k in ('<|startoftranscript|>', f'<|{A.lang}|>', '<|transcribe|>', '<|notimestamps|>')]; n0 = len(ids); on = [o.name for o in dec.get_outputs()]; eot = sp['<|endoftext|>']
while len(ids) < 200:
    o = dec.run(['logits'], {'input_ids': np.array([ids]), 'encoder_hidden_states': H})[0][0, -1]; o[[s for s in g.get('suppress_tokens', []) if s != eot]] = -1e9; o[eot + 1:] = -1e9; k = int(o.argmax())
    if k == eot or ids[-6:] == [ids[-1]] * 6 or (len(ids) > 16 and ids[-6:-3] == ids[-3:] == ids[-9:-6]): break            # it loops on noise
    ids.append(k)
r = dec.run(None, {'input_ids': np.array([ids + [eot]]), 'encoder_hidden_states': H}); C = np.stack([r[on.index(f'cross_attentions.{l}')][0, h] for l, h in g['alignment_heads']])[:, :, :int((t1 - t0) * 50)]
C = (C - C.mean(1, keepdims=True)) / (C.std(1, keepdims=True) + 1e-9); C = -np.stack([medfilt(a, (1, 7)) for a in C]).mean(0)[n0 - 1:]; N, T = C.shape; Q = np.full((N + 1, T + 1), np.inf); Q[0, 0] = 0; tr = np.zeros((N + 1, T + 1), int)
for j in range(1, T + 1):
    for i in range(1, N + 1): c = (Q[i - 1, j - 1], Q[i - 1, j], Q[i, j - 1]); tr[i, j] = b = int(np.argmin(c)); Q[i, j] = C[i - 1, j - 1] + c[b]
i, j, st = N, T, {}
while i > 0 and j > 0: st[i - 1] = j - 1; b = tr[i, j]; i, j = (i - 1, j - 1) if b == 0 else (i - 1, j) if b == 1 else (i, j - 1)
bs = [*range(33, 127), *range(161, 173), *range(174, 256)]; cs = bs[:]; [(bs.append(b), cs.append(256 + len(bs) - 189)) for b in range(256) if b not in bs[:188]]; ud = {chr(c): b for b, c in zip(bs, cs)}; W = []
for q, t in enumerate(ids[n0:]):
    s = bytes(ud[c] for c in inv[t]); a = t0 + st.get(q + 1, 0) / 50
    if s[:1] == b' ' or not W: W.append([a, s])
    else: W[-1][1] += s
for a, s in W: print(f'{a:7.2f}  {s.decode("utf8", "replace").strip()}')
