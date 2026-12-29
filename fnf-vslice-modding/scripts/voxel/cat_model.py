"""Minimal example model: a singing cat made of boxes. Copy this file and change sizes, palettes and faces.
Units: 16 = 1 block. +x right, +y up, +z forward. Textures use 1 pixel per unit."""
from human import *
FUR = pal('#3a2a5c', '#5b4588', '#8063b4', '#a689d6', '#c9b2ee', '#e6d8fb')
CLOTHES = pal('#6a1c14', '#a5321c', '#e0562a', '#ff8a3c', '#ffc06a')
PANTS = pal('#14122c', '#22204a', '#33316a', '#4a4a8c')
COL = {'k': '#1c1030', 'w': '#ffffff', 'v': ('#7dffb0', 'g'), 'm': '#6a1c3c', 't': '#ff7c90', 'n': '#ff9ab0'}   # ('color','g') = glows
FACES = {  # 12 x 9: idle, blink, sing, miss and dead are the names export_character.py uses
 'idle': ['............', '............', '.kkk....kkk.', '.kvk....kvk.', '.kvk....kvk.', '.....nn.....', '....k..k....', '.....kk.....', '............'],
 'blink': ['............', '............', '............', '............', '.kkk....kkk.', '.....nn.....', '....k..k....', '.....kk.....', '............'],
 'sing': ['............', '.kkk....kkk.', '.kvk....kvk.', '.kvk....kvk.', '.....nn.....', '...mmmmmm...', '...mttttm...', '...mttttm...', '....mmmm....'],
 'miss': ['............', '.k........k.', '..kk....kk..', '.kvk....kvk.', '.....nn.....', '....mmmm....', '...mttttm...', '...mmmmmm...', '............'],
 'dead': ['............', '.k.k....k.k.', '..k......k..', '.k.k....k.k.', '.....nn.....', '............', '....mmmm....', '....mttm....', '............']}
def make():
    H = Human(hipY=9, legX=2.5, ankleY=2.5, shoulder=(6.5, 17), elbowY=13, handY=9, neckY=18.5); r = H.r
    def torso(fc, h, w):
        im = rgba(solid(CLOTHES, cloth(h, w, 3 - (fc == 'back'), 3)))
        if fc not in ('top', 'bottom'): im[-1, :, :3] = CLOTHES[0]
        return im
    r.add(box((-4, 9, -3), (4, 18, 3), torso), 'torso')
    for sd, x in (('L', -1), ('R', 1)):
        P = [(box((4, 12, -2), (8, 18, 2), lambda fc, h, w: solid(CLOTHES, cloth(h, w, 3, 30))), 'arm'), (box((4, 9, -2), (8, 13, 2), lambda fc, h, w: solid(FUR, furi(h, w, 3, 31))), 'fore'), (box((4, 7, -2), (8, 10, 2), lambda fc, h, w: solid(FUR, skin(h, w, 4, 32))), 'hand'),
             (box((.5, 2, -2), (4.5, 10, 2), lambda fc, h, w: solid(PANTS, cloth(h, w, 2, 40))), 'leg'), (box((0, 0, -2), (5, 3, 5), lambda fc, h, w: solid(FUR, skin(h, w, 4 - (fc == 'bottom') * 2, 41))), 'foot')]
        for q, b in P: r.add(q if x > 0 else mirror(q), b + sd)
        o = box((3, 28, -1), (6, 32, 1), lambda fc, h, w: solid(FUR, furi(h, w, 3, 50)), [((4.5, 28, 0), (0, 0, -14))]); r.add(o if x > 0 else mirror(o), 'head')
    c = box((-6, 19, -5), (6, 28, 5), lambda fc, h, w: rgba(solid(FUR, furi(h, w, 3 + (fc == 'top'), 60 + len(fc))))); base = c['tex']['front']; c['tex']['front'] = art(FACES['idle'], COL, base)
    r.add(c, 'head', 'head')
    for k, v in FACES.items(): r.variant('head', 'front', k, art(v, COL, base))
    r.bone('tail', 'hip', (0, 11, -3)); r.add(box((-1, 10, -12), (1, 12, -3), lambda fc, h, w: solid(FUR, furi(h, w, 3, 70)), [((0, 11, -3), (38, 0, 0))]), 'tail')
    r.build(); return H
def extra(t, v=0, a=1):
    """Secondary motion per frame: {bone: {r: rotation, t: position, s: scale}}. t goes from 0 to 1 per loop."""
    return {'tail': dict(r=(8 * math.sin(4 * math.pi * t) * a, 26 * math.sin(2 * math.pi * t) * a, 0))}
