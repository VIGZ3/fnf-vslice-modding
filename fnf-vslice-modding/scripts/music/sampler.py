"""Plays real recordings instead of oscillators. Works with any folder of single samples (WAV or FLAC).
    from sampler import *
    tpt  = Pitched(['vsco/Brass/Trumpet/stac/*_v3_*.wav'], r'stac_([A-G])(#?)')      # the regex finds the note name
    kick = Hit(['virt/Samples/mid/kick/*snon_vl4*'], .5, mics=[('kickmic', 1), ('oh', .3), ('mid', .25)])
    y = tpt(72, .2, .9)          # note, seconds, volume -> stereo numpy array at 44.1 kHz
    dist = amp(guitar_track, 9)  # clean guitar -> distorted
    write = limit(mix, -13)      # target LUFS, with a look-ahead limiter
Requires numpy, scipy, numba and ffmpeg. Caching: `import sampler` from another file before pickling, never from __main__."""
import glob, os, re, subprocess, sys
import numpy as np
from scipy.ndimage import map_coordinates, maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chromatic import yin
SR = 44100; rng = np.random.default_rng(7); PC = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
def read(p, sec=9.): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-t', str(sec), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
def trim(x, sec): e = abs(x).max(1); i = max(int(np.argmax(e > e.max() * .06)) - 60, 0); return x[i:i + int(sec * SR)] / (e.max() + 1e-9)
def filt(x, f, kind, n=2): return sosfilt(butter(n, f, kind, fs=SR, output='sos'), x, axis=0)
def shift(x, r, L): return np.stack([map_coordinates(x[:, c], [np.arange(L) * r], order=3, mode='nearest') for c in (0, 1)], 1)
def files(g): return sorted(sum([glob.glob(q) for q in g], []))
class Pitched:
    """Measures every sample's real pitch (names are often an octave off) and drops the ones that don't match their name."""
    def __init__(s, globs, name, sec=2.5):
        s.z = {}; s.i = {}
        for p in files(globs):
            x = trim(read(p, sec + 1), sec); y = resample_poly(np.pad(x.mean(1), (0, 9000))[int(.05 * SR):int(.8 * SR)], 1, 4); f, c = yin(y, SR // 4, 110, 500, 30., 1300.); k = c < .2
            if k.sum() < 4: continue
            m = 69 + 12 * np.log2(np.median(f[k]) / 440); q = re.search(name, os.path.basename(p)); d = (m - PC[q[1].lower()] - {'#': 1, 'b': -1, '': 0}[q[2]] + 6) % 12 - 6
            if abs(d) < .7: s.z.setdefault(round(m - d), []).append((x, m))
        if not s.z: raise ValueError(f'no usable samples in {globs}')
    def __call__(s, note, dur, vol=1., rel=.06):
        k = min(s.z, key=lambda q: abs(q - note) + (.3 if q > note else 0)); a = s.z[k]; i = s.i[k] = s.i.get(k, int(rng.integers(9))) + 1   # round robin
        x, m = a[i % len(a)]; r = 2 ** ((note - m) / 12 + rng.normal(0, .0025) / 12); L = min(int((dur + rel) * SR), int((len(x) - 4) / r)); y = shift(x, r, L)
        return y * (np.clip((L - np.arange(L)) / (rel * SR), 0, 1) ** 1.5)[:, None] * vol
class Hit:
    """mics: [(folder, gain)]. Mixes several microphones of the same hit; the glob must point to the `mid` one."""
    def __init__(s, globs, sec=1.2, mics=None):
        s.a = []; s.i = 0
        for p in files(globs):
            X = [read(q) * g for q, g in ((p.replace('/mid/', f'/{m}/').replace('/mid_', f'/{m}_'), g) for m, g in mics or [('mid', 1)]) if os.path.exists(q)]; n = min(map(len, X)); x = trim(sum(q[:n] for q in X), sec); k = np.arange(len(x)); s.a.append(x * np.clip((len(x) - k) / 3000, 0, 1)[:, None])
        if not s.a: raise ValueError(f'no samples in {globs}')
    def __call__(s, vol=1., dur=None):
        s.i += 1; x = s.a[s.i % len(s.a)]; r = 1 + rng.normal(0, .003); L = int((len(x) - 4) / r); L = min(L, int(dur * SR)) if dur else L
        return shift(x, r, L) * np.clip((L - np.arange(L)) / 900, 0, 1)[:, None] * vol * rng.uniform(.92, 1.04)
def put(bus, t, x, pan=0., human=.003):
    """adds x to the bus at second t, with a few milliseconds of human error"""
    i = max(int((t + rng.normal(0, human)) * SR), 0); e = min(i + len(x), len(bus)); a = (pan + 1) * np.pi / 4
    if e > i: bus[i:e] += x[:e - i] * np.array([np.cos(a), np.sin(a)]) * 1.414
def crush(x, rate=22050, bits=11):
    """old sampler sound: fewer samples and fewer bits"""
    n = max(int(SR / rate), 1); q = 2 ** (bits - 1); return np.round(np.repeat(x[::n], n, axis=0)[:len(x)] * q) / q
def chop(loop, order, rolls=None, speed=None):
    """Re-orders a one-bar drum loop cut in 8 pieces, jungle style: chop(bar, [0,1,2,2,5,1,6,7], rolls={7: 4}, speed={6: 1.5}).
    Record the loop with your own Hit samples and crush() it: the classic breaks (Amen and friends) are not free samples."""
    L = len(loop) // 8; o = []
    for i, k in enumerate(order):
        x = loop[k * L:(k + 1) * L].copy(); r = (speed or {}).get(i); n = (rolls or {}).get(i, 1)
        if r: q = np.arange(L) * r % L; x = np.stack([np.interp(q, np.arange(L), x[:, c]) for c in (0, 1)], 1)
        if n > 1: x = np.concatenate([x[:L // n] * g for g in np.linspace(.6, 1, n)])
        j = np.arange(len(x)); o.append(x * (np.clip(j / 40, 0, 1) * np.clip((len(x) - j) / 120, 0, 1))[:, None])
    return np.concatenate(o)
def tape_stop(x, start, end):
    """slows the mix down to a halt between two seconds: use it right before a drop"""
    i, j = int(start * SR), int(end * SR); q = i + np.cumsum(np.linspace(1, .05, j - i)); x = x.copy(); x[i:j] = np.stack([np.interp(q, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1) * np.linspace(1, .55, j - i)[:, None]; return x
def level(x, db): return x * 10 ** (db / 20) / np.sqrt((x[abs(x).max(1) > .02] ** 2).mean() + 1e-9)
def amp(x, gain=9.):
    y = resample_poly(filt(x, 130, 'high'), 4, 1, axis=0) * gain; y = np.tanh((np.tanh(y + .15) - np.tanh(.15)) * 1.6); y = resample_poly(y, 1, 4, axis=0)[:len(x)]
    y = filt(filt(y, 4600, 'low', 4), 95, 'high'); return y + .5 * filt(filt(y, 1500, 'high', 1), 3200, 'low', 1)
def lufs(x):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.astype('f4').tobytes(), capture_output=True).stderr.decode(); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
def limit(x, target=-13., ceil=.84):
    x = x * 10 ** ((target - lufs(x)) / 20)
    for _ in range(2):
        g = uniform_filter1d(np.minimum(1, ceil / np.maximum(maximum_filter1d(abs(x).max(1), 401), 1e-6)), 401); y = x * g[:, None]; x = x * 10 ** ((target - lufs(y)) / 20)
    return np.clip(y, -.9, .9)
