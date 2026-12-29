#!/usr/bin/env python3
"""Rebuilds the background behind a person with real pixels from other frames, and extends it beyond the frame edges.
Usage: python3 clean_plate.py clip.mp4 plate.png --at 12.37 --near 1.8 2.3 [--crop w:h:x:y] [--margin 170 170 90 50]
--at: second to rebuild (use the last frame of the cutscene, and the stage will match the video). --near: seconds before and after to borrow from.
Needs a camera or a person that moves; what no frame shows is filled in (soft smears at the outer edge are normal: keep them off screen)."""
import argparse, subprocess
import cv2, numpy as np
from cutout import Cutter
ap = argparse.ArgumentParser(); ap.add_argument('clip'); ap.add_argument('out'); ap.add_argument('--at', type=float, required=True); ap.add_argument('--near', type=float, nargs=2, default=(2, 2)); ap.add_argument('--crop'); ap.add_argument('--margin', type=int, nargs=4, default=(170, 170, 90, 50), metavar=('LEFT', 'RIGHT', 'TOP', 'BOTTOM')); A = ap.parse_args()
def frame(t): return cv2.imdecode(np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', A.clip, *(['-vf', 'crop=' + A.crop] if A.crop else []), '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True).stdout, np.uint8), 1)
C = Cutter(); mask = lambda im: cv2.dilate((C.raw('modnet.onnx', im) > .05).astype(np.uint8), np.ones((27, 27))); S = cv2.SIFT_create(7000); g = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
t = frame(A.at); mt = mask(t); kt, dt = S.detectAndCompute(g(t), 1 - mt); h, w = t.shape[:2]; L, R, U, B = A.margin; W, H = w + L + R, h + U + B; P = np.array([[1, 0, L], [0, 1, U], [0, 0, 1.]])
base = np.zeros((H, W), bool); base[U:U + h, L:L + w] = mt == 0; V = cv2.warpPerspective(t.astype(np.float32), P, (W, H)); num = np.zeros((H, W, 3)); den = np.zeros((H, W)); used = 0
for s in sorted([q for q in np.arange(A.at - A.near[0], A.at + A.near[1], .13) if q > 0 and abs(q - A.at) > .05], key=lambda q: abs(q - A.at)):      # the nearest frame in time wins
    im = frame(s)
    if im is None: continue
    m = mask(im); k, d = S.detectAndCompute(g(im), 1 - m); ms = [q[0] for q in cv2.BFMatcher().knnMatch(d, dt, k=2) if len(q) == 2 and q[0].distance < .72 * q[1].distance]
    if len(ms) < 40: continue
    M, inl = cv2.findHomography(np.float32([k[a.queryIdx].pt for a in ms]), np.float32([kt[a.trainIdx].pt for a in ms]), cv2.RANSAC, 3.)
    if M is None or inl.sum() < 35: continue
    e = 1 - m; e[:3] = e[-3:] = 0; e[:, :3] = e[:, -3:] = 0; q = cv2.warpPerspective(im.astype(np.float32), P @ M, (W, H)); v = cv2.warpPerspective(e * 255, P @ M, (W, H)) > 250; o = v & base
    if o.sum() < 5000: continue
    q *= V[o].mean(0) / q[o].mean(0); a = np.clip(cv2.distanceTransform(v.astype(np.uint8), cv2.DIST_L2, 5) / 22, 0, 1) * (1 - np.clip(den, 0, 1)); num += q * a[..., None]; den += a; used += 1
ok = den > .05; Q = cv2.inpaint(np.where(ok[..., None], num / np.maximum(den, 1e-3)[..., None], 0).clip(0, 255).astype(np.uint8), (~ok).astype(np.uint8), 5, cv2.INPAINT_TELEA); a = np.clip(cv2.distanceTransform(base.astype(np.uint8), cv2.DIST_L2, 5) / 14, 0, 1)[..., None]
cv2.imwrite(A.out, (V * a + Q * (1 - a)).clip(0, 255).astype(np.uint8)); print(f'{A.out}: {W}x{H}, {used} frames used, {(~ok & ~base).mean():.0%} invented. The original frame starts at ({L}, {U})')
