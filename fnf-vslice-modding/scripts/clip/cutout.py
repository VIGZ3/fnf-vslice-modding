#!/usr/bin/env python3
"""Cuts a person out of a video: one RGBA PNG per frame, with clean edges, full frame size (so positions are kept).
Usage: python3 cutout.py clip.mp4 out_folder --frames 402:426:3 [313 315 317] [--fps 30] [--crop w:h:x:y]
Library: from cutout import Cutter; rgba = Cutter()(bgr_image)
Two light models are averaged (about 2 s per frame on CPU). BiRefNet looks tempting, but it needs more than 8 GB of RAM."""
import argparse, os, subprocess, tempfile
import cv2, numpy as np
from models import session
class Cutter:
    CFG = {'ormbg.onnx': (1024, 0, 1), 'modnet.onnx': (512, .5, .5)}
    def __init__(s): s.S = {n: session(n) for n in s.CFG}
    def raw(s, n, im):
        z, mu, sd = s.CFG[n]; h, w = im.shape[:2]; x = ((cv2.resize(im, (z, z), interpolation=cv2.INTER_AREA if h > z else cv2.INTER_CUBIC)[:, :, ::-1].astype(np.float32) / 255 - mu) / sd).transpose(2, 0, 1)[None].astype(np.float32)
        o = s.S[n].run(None, {s.S[n].get_inputs()[0].name: x})[0].squeeze(); o = (o - o.min()) / (np.ptp(o) + 1e-9) if o.min() < -.01 or o.max() > 1.01 else o; return cv2.resize(o, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    def __call__(s, im, lo=.40, hi=.86):
        """lo/hi: raise lo if bits of background stick to the person, lower it if hair or fingers vanish"""
        m = s.raw('modnet.onnx', im); ys, xs = np.where(m > .5); x0, x1 = max(xs.min() - 70, 0), min(xs.max() + 70, im.shape[1]); c = im[:, x0:x1]; a = np.clip(((s.raw('ormbg.onnx', c) + s.raw('modnet.onnx', c)) / 2 - lo) / (hi - lo), 0, 1)
        n, l, st, _ = cv2.connectedComponentsWithStats((a > .35).astype(np.uint8)); a = cv2.erode((a * cv2.dilate((l == 1 + np.argmax(st[1:, 4])).astype(np.uint8), np.ones((9, 9)))).astype(np.float32), np.ones((2, 2)))
        core = (a > .93).astype(np.uint8); _, lab = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ly, lx = np.where(core > 0); ix = np.zeros(lab.max() + 1, int); ix[lab[ly, lx]] = np.arange(len(ly))
        w = np.clip((a - .5) / .43, 0, 1)[..., None]; c = c * w + c[ly[ix[lab]], lx[ix[lab]]] * (1 - w)                       # the edge takes the person's color, not the background's
        o = np.zeros((*im.shape[:2], 4), np.uint8); o[:, x0:x1] = np.dstack([c, a * 255]).clip(0, 255); return o
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('clip'); ap.add_argument('out'); ap.add_argument('--frames', nargs='+', required=True); ap.add_argument('--fps', type=int, default=30); ap.add_argument('--crop'); A = ap.parse_args(); os.makedirs(A.out, exist_ok=True); C = Cutter()
    F = sorted({i for q in A.frames for i in (range(*map(int, q.split(':'))) if ':' in q else [int(q)])})
    with tempfile.TemporaryDirectory() as T:
        for i in F:                                            # frame i of the clip resampled to --fps, counting from 0
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(i / A.fps), '-i', A.clip, *(['-vf', 'crop=' + A.crop] if A.crop else []), '-frames:v', '1', T + '/f.png'], check=True); cv2.imwrite(f'{A.out}/{i:05d}.png', C(cv2.imread(T + '/f.png')))
    print(len(F), 'cutouts in', A.out)
