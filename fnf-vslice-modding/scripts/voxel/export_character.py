#!/usr/bin/env python3
"""Renders a box model (make() -> Human) and creates a Sparrow atlas + character JSON + icon for V-Slice.
Usage: python3 export_character.py cat_model.py --id cat --mod <mod_folder> [--player] [--gf] [--ppu 11] [--preview]
--player: draws it facing left and adds misses and death. --gf: danceLeft/danceRight. --preview: just one quick PNG sheet.
Requires gcc, numpy and opencv-python."""
import argparse, importlib.util, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from human import *
from engine import atlas, save, sprite
ap = argparse.ArgumentParser(); ap.add_argument('model'); ap.add_argument('--id', required=True); ap.add_argument('--mod', default='.'); ap.add_argument('--player', action='store_true'); ap.add_argument('--gf', action='store_true'); ap.add_argument('--ppu', type=float, default=11); ap.add_argument('--yaw', type=float, default=38); ap.add_argument('--preview', action='store_true'); A = ap.parse_args()
sp = importlib.util.spec_from_file_location('model', A.model); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M); H = M.make(); EX = getattr(M, 'extra', lambda t, v=0, a=1: {})
W, HH = 760, 720; CY = 19; NL = {'L': 'R', 'R': 'L'}
def flip(P):
    o = {}
    for k, v in P.items():
        if k in ('footL', 'footR'): o['foot' + NL[k[-1]]] = (-v[0], v[1], v[2])
        elif k == 'hip': o[k] = (-v[0], v[1], v[2])
        elif k in ('ts', 'hs'): o[k] = v
        else: o[k[:-1] + NL[k[-1]] if k[-1] in NL else k] = (v[0], -v[1], -v[2])
    return o
def shot(P, face, t=0, v=0, a=1): return sprite(H.r, {**H.pose(**(flip(P) if A.player else P), tex={'head': face}), **EX(t, v, a)}, -A.yaw if A.player else A.yaw, W=W, H=HH, ppu=A.ppu, cy=CY)
# poses in the opponent's frame (facing right). Exaggerate: the silhouette must read on its own.
B = dict(armR=(-20, 0, 14), foreR=(-60, 0, -20), armL=(12, 0, -14), foreL=(-32, 0, 0), torso=(3, 0, 0))
S = {'RIGHT': dict(hip=(0, -1.4, 2.6), torso=(17, -8, 0), head=(-12, 10, 5), armL=(38, 0, -30), armR=(-34, 0, 10), footL=(0, 0, -2.2)), 'LEFT': dict(hip=(0, -1, -2.2), torso=(-13, 16, 5), head=(-6, -16, -10), armL=(-52, 0, -52), foreR=(-84, 0, -34), footR=(0, 0, 1.8)),
     'UP': dict(hip=(0, 1, 0), ts=(.96, 1.08, .96), torso=(-9, 0, -4), head=(-24, 0, 6), armL=(-158, 0, -18), armR=(-48, 0, 18)), 'DOWN': dict(hip=(0, -3.4, .4), ts=(1.05, .93, 1.05), torso=(22, 6, 0), head=(2, -4, -6), armL=(10, 0, -62), footL=(-1.6, 0, 0), footR=(1.6, 0, 0))}
F = []; AN = []
def an(n, L, **k):
    for i, im in enumerate(L): F.append((f'{n}{i:04d}', im))
    AN.append({'name': n, 'prefix': n + '0', **k}); print(n, len(L), flush=True)
def bounce(i, n, side=0):
    t = i / n; b = math.cos(4 * math.pi * t) if not side else math.exp(-3 * t); q = math.sin(2 * math.pi * t) if not side else side * (1 - math.exp(-7 * t)) * 1.4
    return shot(addp(B, dict(hip=(q * .6, -1.3 * b, 0), ts=(1 + .025 * b, 1 - .04 * b, 1 + .025 * b), torso=(3 * b, 5 * q, 2 * q), head=(4 * b, -4 * q, -6 * q), armL=(6 * b, 0, -4 * b))), 'blink' if not side and i in (9, 10) else 'idle', t)
if A.preview:
    save(f'{A.id}-preview.png', np.concatenate([bounce(0, 16)] + [shot({**B, **S[d]}, 'sing') for d in S], 1)); print(f'{A.id}-preview.png'); sys.exit()
if A.gf:
    for n, l in (('danceLeft', -1), ('danceRight', 1)): an(n, [bounce(i, 8, l) for i in range(8)])
    an('cheer', [shot(addp(B, dict(hip=(0, 2 * abs(math.sin(i * .75)), 0), armL=(-150, 0, 0), armR=(-120, 0, 0))), 'sing', i / 12) for i in range(12)]); an('sad', [shot(addp(B, dict(head=(16, 0, 0), torso=(8, 0, 0))), 'miss')] * 8)
else:
    an('idle', [bounce(i, 16) for i in range(16)])
    for d, P in S.items():
        Q = {**B, **P}; an('sing' + d, [shot(mixp(B, Q, e), 'sing', i * .05, (.8, 1, .5, .2, 0, 0)[i]) for i, e in enumerate((.62, 1.16, 1.06, 1, .98, .97))]); an(f'sing{d}-hold', [shot(addp(mixp(B, Q, .97), dict(head=(2.5 * math.sin(math.pi * i / 2), 0, 1.5 * math.cos(math.pi * i / 2)))), 'sing', .3) for i in range(4)], looped=True, frameRate=16)
        if A.player: an(f'sing{d}miss', [shot(addp(mixp(B, Q, e), dict(head=(12, 0, 0))), 'miss') for e in (.5, .9, .8, .75, .72, .7)])
    if A.player:
        T = dict(hip=(0, -6, 0), torso=(38, 0, 0), head=(20, 0, 10), armL=(30, 0, -50), armR=(30, 0, 50)); an('firstDeath', [shot(mixp(B, {**B, **T}, min(1, (i / 12) ** 2) - .25 * math.sin(min(i, 8) / 8 * math.pi)), 'dead', i / 20) for i in range(20)])
        an('deathLoop', [shot(addp({**B, **T}, dict(torso=(2 * math.sin(i * math.pi / 4), 0, 0))), 'dead', i / 8) for i in range(8)], looped=True, frameRate=12); an('deathConfirm', [shot(mixp({**B, **T}, {**B, **S['UP']}, min(1, i / 6)), 'dead' if i < 4 else 'sing') for i in range(16)])
al = np.max([f[..., 3] for _, f in F], 0); ys = np.where(al.max(1) > 8)[0]; xs = np.where(al.max(0) > 8)[0]; hw = max(W // 2 - xs[0], xs[-1] - W // 2) + 4; y0, y1 = max(ys[0] - 4, 0), min(ys[-1] + 5, HH); x0, x1 = max(W // 2 - hw, 0), min(W // 2 + hw, W)
if ys[0] < 3 or ys[-1] > HH - 4 or xs[0] < 3 or xs[-1] > W - 4: print('WARNING: the character touches the edge of the frame; lower --ppu')
print('atlas', atlas([(n, f[y0:y1, x0:x1]) for n, f in F], f'{A.mod}/shared/images/characters/{A.id}'))
ic = []
for c in ('idle', 'miss', 'sing'):   # normal, losing, winning; the icon faces right
    keep = [('head' == q['bone']) for q in H.r.parts]; tx = H.r.base['tex'].copy(); H.r.base['tex'][~np.array(keep)] = -1; g = sprite(H.r, H.pose(tex={'head': c}), 34, W=700, H=700, ppu=30, cy=24, outline=14, spp=2); H.r.base['tex'] = tx
    ys, xs = np.where(g[..., 3] > 8); g = g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = 138 / max(g.shape[:2]); import cv2; g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); z = np.zeros((150, 150, 4), 'u1'); a, b = (150 - g.shape[0]) // 2, (150 - g.shape[1]) // 2; z[a:a + g.shape[0], b:b + g.shape[1]] = g; ic.append(z)
save(f'{A.mod}/images/icons/icon-{A.id}.png', np.hstack(ic))
os.makedirs(f'{A.mod}/data/characters', exist_ok=True)
json.dump({'version': '1.0.0', 'name': A.id, 'renderType': 'sparrow', 'assetPath': f'characters/{A.id}', 'startingAnimation': 'danceRight' if A.gf else 'idle', 'singTime': 8, 'danceEvery': 1 if A.gf else 2, 'offsets': [0, 0], 'cameraOffsets': [0, 0], 'healthIcon': {'id': A.id}, 'flipX': A.player, 'animations': AN}, open(f'{A.mod}/data/characters/{A.id}.json', 'w'), indent=1); print('Character', A.id, 'ready in', A.mod)
