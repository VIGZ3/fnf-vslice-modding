#!/usr/bin/env python3
"""Turns syllables from a recording into a tuned voice (TD-PSOLA: the pitch is fixed, the throat stays the same).
CLI: python3 chromatic.py clip.mp4 out.wav --syllable 11.95 12.08 12.24 12.32 [--low C3 --high C6] [--scream]
     the four times are, in seconds: start, vowel start, vowel end, end. The vowel is the part that gets stretched.
Library:
    v = Voice('clip.mp4', quiet=[(12.6, 13.1)])            # quiet = stretches with no voice, to learn the noise
    v.syllable('rro', 11.95, 12.08, 12.24, 12.32, scream=True)
    y = v.sing('rro', 69, .4, to=76); track.put(beat - v.lead, y)    # numpy, mono, 44.1 kHz
Requires numpy, scipy, numba and ffmpeg."""
import argparse, re, subprocess, wave
import numpy as np
from numba import njit
from scipy.ndimage import uniform_filter
from scipy.signal import butter, istft, resample_poly, sosfiltfilt, stft
SR = 44100
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def midi(s): m = re.match(r'([A-Ga-g])([#b]?)(-?\d)$', s); return 12 * (int(m[3]) + 1) + dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)[m[1].lower()] + {'#': 1, 'b': -1, '': 0}[m[2]]
def load(path): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
def filt(x, f, kind, n=4): return sosfiltfilt(butter(n, f, kind, fs=SR, output='sos'), x)
@njit(cache=True)
def yin(x, r, hop, W, lo, hi, th=.18):
    """fundamental frequency and doubt (0 = sure) every `hop` samples"""
    a = int(r / hi); b = int(r / lo); n = max((len(x) - W - b - 2) // hop, 0); f = np.zeros(n); c = np.ones(n)
    for i in range(n):
        s = i * hop; d = np.zeros(b + 2); m = np.ones(b + 2); cs = 0.
        for t in range(1, b + 2):
            q = 0.
            for j in range(W): e = x[s + j] - x[s + j + t]; q += e * e
            d[t] = q; cs += q; m[t] = q * t / (cs + 1e-12)
        k = -1
        for t in range(a, b):
            if m[t] < th and m[t] <= m[t + 1]: k = t; break
        if k < 0: k = a + int(np.argmin(m[a:b]))
        c[i] = m[k]; den = m[k - 1] - 2 * m[k] + m[k + 1]; f[i] = r / (k + (.5 * (m[k - 1] - m[k + 1]) / den if abs(den) > 1e-9 else 0.))
    return f, c
class Voice:
    def __init__(s, path, quiet=()):
        x = filt(load(path), 140, 'high'); f, t, Z = stft(x, SR, nperseg=2048, noverlap=1536)
        q = [i for a, b in quiet for i in np.where((t > a) & (t < b))[0]]
        if q:                                                  # gentle noise reduction learned from the gaps
            N = np.sqrt((abs(Z[:, q]) ** 2).mean(1))[:, None]; G = np.clip(1 - 1.6 * N / (abs(Z) + 1e-9), .08, 1)
            x = istft(Z * uniform_filter(G, (3, 3)), SR, nperseg=2048, noverlap=1536)[1][:len(x)]
        s.x = x; s.f0, s.c0 = yin(resample_poly(x, 1, 2), SR // 2, 110, 441, 95., 620.); s.t = (np.arange(len(s.f0)) * 110 + 220) / (SR / 2); s.S = {}
    def syllable(s, name, a, va, vb, b, scream=False):
        """scream=True when the voice is above ~330 Hz: fixes octave errors upwards"""
        k = (s.t >= a) & (s.t <= b); g = s.f0[k].copy(); c = s.c0[k]; tt = s.t[k]; ref = np.median(g[c < .3]) if (c < .3).any() else np.median(g)
        if scream and ref < 330: ref *= 2
        if not scream and ref < 135: ref *= 2
        for i in range(len(g)):
            o = g[i] * np.array([.5, 1, 2, 3]); g[i] = o[np.argmin(abs(np.log(o / ref)))]
            if abs(np.log(g[i] / ref)) > .3 or c[i] > .45: g[i] = ref
        x = s.x[int(a * SR):int(b * SR)]; fz = lambda p: np.interp(a + p / SR, tt, g); sm = filt(x, 900 if scream else 700, 'low', 2)
        v0 = int((va - a) * SR); c0 = v0 + int(np.argmax(sm[v0:v0 + int(SR / fz(v0)) + 1])); m = [c0]
        for d in (-1, 1):                                       # one mark per pulse of the vocal cords
            p = c0
            while True:
                T = SR / fz(p); q = int(p + d * T); w = max(int(T * .22), 2)
                if q - w < 1 or q + w >= len(x) - 1: break
                q += int(np.argmax(sm[q - w:q + w + 1])) - w; m.append(q); p = q
        s.S[name] = (x, np.array(sorted(m)), fz, v0, int((vb - a) * SR))
    def sing(s, name, note, dur, to=None, prev=None, vib=.2, formant=1., drive=0., gain=1., rel=.03):
        """to: slides to that note halfway through. prev: arrives gliding from the previous note. formant: <1 giant, >1 chipmunk.
        drive: 0-1, voice breaking up. After each call, s.lead = seconds of consonant: place the audio at (beat - s.lead) so the vowel lands on the beat."""
        x, m, fz, va, vb = s.S[name]; D = int(dur * SR); L = len(x); con = int(min(.09, .45 * dur) * SR); skip = max(va - con, 0); h = va - skip; D += h; tail = L - vb
        ts = min(1., .3 * D / max(tail, 1)); tl = int(tail * ts); mid = max(D - h - tl, 0); V = vb - va; s.lead = h / SR
        def src(o):
            if o < h: return skip + o
            o -= h
            if o < mid:
                if mid <= V: return va + o * V / max(mid, 1)
                u = o % (2 * V); return va + (u if u < V else 2 * V - u)      # back and forth through the vowel
            return vb + (o - mid) / max(ts, 1e-6)
        def pitch(t):
            t -= h / SR; p = note
            if to is not None: u = min(max((t / dur - .3) / .35, 0), 1); p = note + (to - note) * u * u * (3 - 2 * u)
            if prev is not None: p += max(min(prev - note, 9), -9) * np.exp(-max(t, 0) * 60)
            return p + vib * np.sin(2 * np.pi * 5.8 * t) * min(max((t - .16) * 6, 0), 1)
        out = np.zeros(D + 8000); wn = np.zeros(D + 8000); o = 0.; X = np.arange(L)
        while o < D:
            c = m[int(np.argmin(abs(m - src(int(o)))))]; T0 = SR / fz(c); T1 = SR / hz(pitch(o / SR)); H = int(min(T0, 1.6 * T1) / formant); k = np.arange(-H, H + 1); w = np.hanning(2 * H + 1); p = int(o) + int(1.2 * T0) - H
            q = max(-p, 0); e = min(2 * H + 1, len(out) - p); out[p + q:p + e] += (np.interp(c + k * formant, X, x, 0, 0) * w)[q:e]; wn[p + q:p + e] += w[q:e]; o += T1
        y = (out / np.maximum(np.sqrt(np.maximum(wn, .25)), .5))[int(1.2 * SR / fz(m[0])):][:D + int(rel * SR)]
        if h > 50:                                              # the consonant's hiss, untouched
            u = filt(np.pad(x[skip:skip + h], (400, 400)), 2500, 'high')[400:-400]; k = min(len(u), len(y)); y[:k] += .8 * u[:k] * np.linspace(1, .2, k)
        if drive: y = y / (abs(y).max() + 1e-9); y = (1 - drive) * y + drive * np.tanh(y * 6) * .7
        y *= .2 / max(np.sqrt(np.convolve(y ** 2, np.ones(1100) / 1100, 'same')).max(), .01); k = np.arange(len(y))
        return y * np.clip(k / 90, 0, 1) * np.clip((len(y) - k) / (rel * SR + 200), 0, 1) * gain
def error(y, note):
    """semitones off, looking near the expected note: on hoarse screams a free search locks onto a harmonic and lies"""
    f, c = yin(np.pad(resample_poly(y[int(.2 * SR):int(.5 * SR)], 1, 2), (0, 2500)), SR // 2, 220, 441, hz(note) * .7, hz(note) * 1.42, .3); return float(12 * np.log2(np.median(f[:24]) / hz(note)))
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('clip'); ap.add_argument('out'); ap.add_argument('--syllable', nargs=4, type=float, required=True); ap.add_argument('--low', default='C3'); ap.add_argument('--high', default='C6'); ap.add_argument('--scream', action='store_true'); A = ap.parse_args()
    v = Voice(A.clip); v.syllable('s', *A.syllable, scream=A.scream); L = []; bad = []
    for n in range(midi(A.low), midi(A.high) + 1): y = v.sing('s', n, .55, vib=0); bad.append(abs(error(y, n))); L.append(np.pad(y, (0, int(.75 * SR) - len(y))))
    x = np.concatenate(L); x = (x / abs(x).max() * .89 * 32767).astype('<i2')
    with wave.open(A.out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
    print(f'{len(L)} notes, one every 0.75 s · worst error {max(bad):.2f} semitones · {A.out}')
