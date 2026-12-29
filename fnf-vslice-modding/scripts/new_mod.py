#!/usr/bin/env python3
"""Creates a minimal V-Slice mod that already works: a song with vocals, a chart in 3 difficulties, 3 characters, a stage,
a custom note style, a week, a note kind, an event and an example module. Art and music are placeholders: replace them.

Usage:  python3 new_mod.py <target_folder> --id myweek --title "My Week" [--bpm 140]
Requires numpy, Pillow and ffmpeg.
"""
import argparse, json, math, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument('dest'); ap.add_argument('--id', default='myweek'); ap.add_argument('--title', default='My Week'); ap.add_argument('--bpm', type=float, default=140); A = ap.parse_args()
ID = re.sub(r'-+', '-', re.sub(r'[^a-z0-9-]', '', A.id.lower())).strip('-')
if not re.match(r'[a-z]', ID): ap.error(f'--id "{A.id}" is not valid: it must start with a letter (a-z) and use only letters, digits and hyphens; class names are built from it')
if not 30 <= A.bpm <= 400: ap.error('--bpm must be between 30 and 400')
if os.path.isdir(A.dest) and os.listdir(A.dest): ap.error(f"{A.dest} already exists and is not empty: choose another folder so your work isn't overwritten")
HX = re.sub(r'\s+', ' ', A.title).replace('\\', '\\\\').replace("'", "\\'").replace('$', '$$')   # title inside a Haxe string
CL = ''.join(w.capitalize() for w in ID.split('-')); D = A.dest; SONG = ID + '-one'
def p(x): q = os.path.join(D, x); os.makedirs(os.path.dirname(q), exist_ok=True); return q
def J(x, o): json.dump(o, open(p(x), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
def T(x, s): open(p(x), 'w', encoding='utf-8').write(s.lstrip('\n'))
def atlas(x, frames, W=2048):
    """frames: [(name, RGBA image)] -> x.png + x.xml (Sparrow, trimmed)."""
    X = Y = R = 0; L = []
    for n, im in frames:
        b = im.getbbox() or (0, 0, 1, 1); c = im.crop(b); w, h = c.size
        if X + w + 2 > W: X = 0; Y += R + 2; R = 0
        L.append((n, c, X, Y, b, im.size)); X += w + 2; R = max(R, h)
    S = Image.new('RGBA', (W, Y + R)); o = [f'<?xml version="1.0" encoding="utf-8"?>\n<TextureAtlas imagePath="{os.path.basename(x)}.png">']
    for n, c, X, Y, b, s in L: S.paste(c, (X, Y)); o.append(f'<SubTexture name="{n}" x="{X}" y="{Y}" width="{c.size[0]}" height="{c.size[1]}" frameX="{-b[0]}" frameY="{-b[1]}" frameWidth="{s[0]}" frameHeight="{s[1]}"/>')
    S.save(p(x + '.png')); open(p(x + '.xml'), 'w').write('\n'.join(o) + '\n</TextureAtlas>\n')
# ---------------------------------------------------------------- placeholder characters
def dummy(col, dx=0, dy=0, mouth=0, arm=0, eyes=1, tint=None):
    im = Image.new('RGBA', (420, 460)); g = ImageDraw.Draw(im); O = (24, 16, 36, 255); C = tint or col; S = tuple(int(v * .7) for v in C[:3]) + (255,)
    def b(x, y, w, h, c): g.rectangle((x - 5, y - 5, x + w + 5, y + h + 5), O); g.rectangle((x, y, x + w, y + h), c)
    b(160, 390, 36, 60, S); b(222, 390, 36, 60, S); b(150 + dx / 2, 270 + dy / 2, 118, 125 - dy / 2, C); b(110 + dx, 280 + dy - arm, 34, 84, S); b(276 + dx, 280 + dy - arm * .4, 34, 84, S); b(120 + dx, 100 + dy, 180, 160, C)
    for x in (190, 252):
        if eyes: g.rectangle((x + dx, 145 + dy, x + 20 + dx, 185 + dy), O); g.rectangle((x + 5 + dx, 150 + dy, x + 12 + dx, 162 + dy), (255, 255, 255, 255))
        else: g.rectangle((x + dx, 166 + dy, x + 22 + dx, 174 + dy), O)
    g.rectangle((214 + dx, 205 + dy, 252 + dx, 211 + dy + mouth), (120, 20, 50, 255) if mouth else O); return im
P = {'LEFT': (-34, 0, 24, 0), 'DOWN': (0, 40, 18, -20), 'UP': (0, -36, 34, 90), 'RIGHT': (34, 0, 24, 30)}
def character(cid, col, player=False, girlfriend=False):
    F = []; AN = []
    def an(n, ims, **k):
        for i, im in enumerate(ims): F.append((f'{n}{i:04d}', im))
        AN.append({'name': n, 'prefix': n + '0', **k})     # the trailing 0 keeps "singLEFT" from also matching "singLEFTmiss"
    if girlfriend:
        for n, s in (('danceLeft', -1), ('danceRight', 1)): an(n, [dummy(col, s * 16 * e, 14 * math.sin(e * math.pi)) for e in (.3, .7, .9, 1, 1, 1)])
        an('cheer', [dummy(col, 0, -20 * abs(math.sin(i)), 20, 80) for i in range(10)]); an('sad', [dummy(col, 0, 20, 0, -10, 0) for _ in range(8)])
    else:
        an('idle', [dummy(col, 0, 16 * math.exp(-i / 3)) for i in range(10)])
        for d, (x, y, m, a) in P.items():
            an('sing' + d, [dummy(col, x * e, y * e, m, a * e) for e in (.7, 1.15, 1.05, 1)])
            an(f'sing{d}-hold', [dummy(col, x, y, m + 6 * k, a) for k in (0, 1)], looped=True, frameRate=12)
            if player: an(f'sing{d}miss', [dummy(col, x * e, y * e + 8, 8, 0, 0, tuple(int(v * .55 + 40) for v in col[:3]) + (255,)) for e in (1.1, 1, 1, 1)])
        if player:
            an('firstDeath', [dummy(col, 0, 5 * i, 20, 0, 0) for i in range(12)]); an('deathLoop', [dummy(col, 0, 60 + 4 * k, 0, 0, 0) for k in (0, 1)], looped=True, frameRate=4); an('deathConfirm', [dummy(col, 0, 60 - 8 * i, 20, 10 * i) for i in range(12)])
    if player: F[:] = [(n, im.transpose(Image.FLIP_LEFT_RIGHT)) for n, im in F]   # the player is drawn facing left + flipX:true
    atlas(f'shared/images/characters/{cid}', F)
    ic = Image.new('RGBA', (450, 150))
    for i in range(3): h = dummy(col, 0, 0, (0, 0, 24)[i], 0, i != 1).crop((105, 85, 315, 270)).resize((136, 120)); ic.paste(h, (150 * i + 7, 15), h)
    ic.save(p(f'images/icons/icon-{cid}.png'))
    J(f'data/characters/{cid}.json', {'version': '1.0.0', 'name': cid, 'renderType': 'sparrow', 'assetPath': f'characters/{cid}', 'startingAnimation': 'danceRight' if girlfriend else 'idle', 'singTime': 8, 'danceEvery': 1 if girlfriend else 2, 'offsets': [0, 0], 'cameraOffsets': [0, 0], 'healthIcon': {'id': cid}, 'flipX': player, 'animations': AN})
character(ID + '-hero', (70, 190, 230, 255), player=True); character(ID + '-rival', (235, 110, 70, 255)); character(ID + '-friend', (240, 200, 90, 255), girlfriend=True)
# ---------------------------------------------------------------- stage
sky = Image.new('RGB', (1600, 900)); g = ImageDraw.Draw(sky)
for y in range(900): u = y / 900; g.line((0, y, 1600, y), (int(60 + 180 * u), int(50 + 110 * u), int(120 + 60 * u)))
sky.save(p(f'shared/images/{ID}/sky.png')); su = Image.new('RGBA', (2560, 500)); g = ImageDraw.Draw(su)
for i in range(40):
    for j in range(8): c = 70 + (i * 7 + j * 13) % 5 * 9; g.rectangle((i * 64, j * 64, i * 64 + 63, j * 64 + 63), (c, c + 40, c + 10, 255))
su.save(p(f'shared/images/{ID}/floor.png'))
ch = lambda z, x, y, c: {'zIndex': z, 'position': [x, y], 'scale': 1.0, 'cameraOffsets': c}   # position = the character's feet
J(f'data/stages/{ID}Stage.json', {'version': '1.0.0', 'name': A.title, 'cameraZoom': .85, 'props': [
    {'name': 'sky', 'assetPath': f'{ID}/sky', 'position': [-100, -150], 'scale': [1.7, 1.7], 'zIndex': 0, 'scroll': [.2, .2]},
    {'name': 'floor', 'assetPath': f'{ID}/floor', 'position': [0, 1080], 'scale': [1, 1], 'zIndex': 10, 'scroll': [1, 1]}],
    'characters': {'gf': ch(100, 1280, 1150, [0, -60]), 'dad': ch(200, 900, 1240, [240, -120]), 'bf': ch(300, 1660, 1240, [-240, -120])}})
# ---------------------------------------------------------------- notestyle
DI = ['left', 'down', 'up', 'right']; CO = dict(left=(176, 76, 240), down=(34, 200, 244), up=(56, 216, 76), right=(250, 60, 92)); ANG = dict(left=90, down=180, up=0, right=270)
def arrow(d, col, edge=(20, 12, 34), s=160, halo=None):
    im = Image.new('RGBA', (s, s)); g = ImageDraw.Draw(im); c = s / 2; q = [(0, -62), (62, 6), (28, 6), (28, 62), (-28, 62), (-28, 6), (-62, 6)]
    if halo: g.ellipse((c - 78, c - 78, c + 78, c + 78), outline=halo, width=9)
    g.polygon([(c + x * 1.13, c + y * 1.13) for x, y in q], edge + (255,)); g.polygon([(c + x * .92, c + y * .92) for x, y in q], tuple(col) + (255,)); return im.rotate(ANG[d])
gray = (120, 118, 140); lighter = lambda c: tuple(min(255, v + 90) for v in c); cap = str.capitalize; tr = lambda v, w: {k: f(v, w) for k, f in w.items()}
atlas(f'shared/images/{ID}/notes', [(f'note{cap(d)}0001', arrow(d, CO[d])) for d in DI], 1024)
atlas(f'shared/images/{ID}/specialNotes', [(f'note{cap(d)}{i:04d}', arrow(d, lighter(CO[d]), (90, 60, 0), halo=(255, 220 - 60 * i, 80, 255))) for d in DI for i in (0, 1)], 1024)
R = []; ns = {}
def frame(im, s=230): q = Image.new('RGBA', (s, s)); q.paste(im, ((s - im.width) // 2, (s - im.height) // 2)); return q   # 230 px frame: with 160 the receptor sits 27 px away from where the note lands
for d in DI:
    for k, c in (('static', gray), ('press', tuple(int(v * .7) for v in CO[d])), ('confirm', lighter(CO[d]))): R.append((f'{k}{cap(d)}0001', frame(arrow(d, c, s=160))))
    ns |= {f'{d}Static': {'prefix': f'static{cap(d)}0'}, f'{d}Press': {'prefix': f'press{cap(d)}0'}, f'{d}Confirm': {'prefix': f'confirm{cap(d)}0'}, f'{d}ConfirmHold': {'prefix': f'confirm{cap(d)}0', 'looped': True}}
atlas(f'shared/images/{ID}/receptors', R, 1024)
sus = Image.new('RGBA', (416, 88)); g = ImageDraw.Draw(sus)                               # 8 columns: body and tail per direction
for i, d in enumerate(DI): g.rectangle((i * 104 + 6, 0, i * 104 + 45, 88), CO[d] + (255,)); g.polygon([(i * 104 + 58, 0), (i * 104 + 97, 0), (i * 104 + 77, 38)], CO[d] + (255,))
sus.save(p(f'shared/images/{ID}/sustain.png'))
nd = {d: {'prefix': f'note{cap(d)}0', 'frameRate': 12, 'looped': True} for d in DI}
def label(n, t, c):
    im = Image.new('RGBA', (40 + 34 * len(t), 90)); g = ImageDraw.Draw(im)
    from PIL import ImageFont
    f = ImageFont.load_default(56); g.text((12, 6), t, c, f, stroke_width=7, stroke_fill=(20, 12, 34, 255)); b = im.getbbox(); im.crop(b).save(p(f'shared/images/{ID}/{n}.png'))
for n, t, c in (('sick', 'SICK!', (255, 210, 70)), ('good', 'GOOD!', (90, 220, 100)), ('bad', 'BAD', (150, 160, 200)), ('shit', 'YIKES', (230, 90, 90)), ('two', 'READY?', (80, 180, 240)), ('one', 'SET?', (255, 190, 60)), ('go', 'GO!', (250, 80, 100)), *((f'num{i}', str(i), (255, 245, 225)) for i in range(10))): label(n, t, c)
A2 = {'note': {'assetPath': f'shared:{ID}/notes', 'scale': .7, 'data': nd}, 'noteStrumline': {'assetPath': f'shared:{ID}/receptors', 'scale': .7, 'offsets': [-2, 4], 'data': ns}, 'holdNote': {'assetPath': f'{ID}/sustain', 'scale': .7, 'data': {}},
    'holdNoteCover': {'assetPath': '', 'data': {'enabled': False}}}   # without this the game crashes on the first hold note
for n in ('Sick', 'Good', 'Bad', 'Shit'): A2['judgement' + n] = {'assetPath': f'shared:{ID}/{n.lower()}', 'scale': 1.0, 'isPixel': False}
for i in range(10): A2[f'comboNumber{i}'] = {'assetPath': f'shared:{ID}/num{i}', 'scale': .8, 'isPixel': False}
for k, n in (('Three', None), ('Two', 'two'), ('One', 'one'), ('Go', 'go')): A2['countdown' + k] = {'assetPath': n and f'shared:{ID}/{n}', 'scale': 1.0, 'data': {'audioPath': f'shared:gameplay/countdown/{ID}/intro{k if k != "Go" else "GO"}'}}
J(f'data/notestyles/{ID}.json', {'version': '1.1.0', 'name': A.title, 'author': 'me', 'fallback': 'funkin', 'assets': A2})
J(f'data/notestyles/{ID}-special.json', {'version': '1.1.0', 'name': 'Special', 'author': 'me', 'fallback': ID, 'assets': {'note': {'assetPath': f'shared:{ID}/specialNotes', 'scale': .7, 'data': nd}}})
# ---------------------------------------------------------------- placeholder music: swap in your own (scripts/music/daw.py)
SR = 44100; ST = 60 / A.bpm / 4; BARS = 24; N = int((BARS * 16 * ST + 2) * SR); inst = np.zeros(N); vo = {'r': np.zeros(N), 'h': np.zeros(N)}; rg = np.random.default_rng(1)
def put(b, t, x): i = int(t * SR); e = min(N, i + len(x)); b[i:e] += x[:e - i]
def tone(m, d, a=.2, kind=1):
    t = np.arange(int(d * SR)) / SR; f = 440 * 2 ** ((m - 69) / 12); x = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9) if k * f < 9000 and (kind or k % 2)); return a * x * np.minimum(1, t * 200) * np.minimum(1, (d - t) * 60)
K = [57, 53, 48, 55]; ESC = [0, 3, 5, 7, 10, 12]
def kick(): t = np.arange(int(.3 * SR)) / SR; return .8 * np.sin(2 * np.pi * (50 * t + 18 * (1 - np.exp(-t * 30)) / 3)) * np.exp(-t * 9)
def snare(): t = np.arange(int(.2 * SR)) / SR; return rg.normal(0, .25, len(t)) * np.exp(-t * 20)
EV = []; motif = [(0, 2, 0), (2, 2, 2), (4, 2, 3), (6, 2, 2), (8, 2, 4), (10, 2, 3), (12, 4, 1)]; variant = [(0, 2, 3), (2, 1, 3), (3, 1, 2), (4, 2, 4), (6, 2, 5), (8, 4, 3), (12, 2, 1), (14, 2, 0)]
for b in range(BARS):
    r = K[b % 4]
    for q in range(4): put(inst, (b * 16 + q * 4) * ST, kick() if q % 2 == 0 else snare())
    for q in range(8): put(inst, (b * 16 + q * 2) * ST, tone(r - 24, ST * 1.8, .16))
    for m in (r, r + 7, r + 12): put(inst, b * 16 * ST, tone(m, 15 * ST, .035))
    if b < 2 or b >= BARS - 2: continue
    who = 'r' if (b - 2) // 2 % 2 == 0 else 'h'
    for s, d, n in (motif if b % 2 == 0 else variant): put(vo[who], (b * 16 + s) * ST, tone(69 + ESC[n] + (0 if who == 'h' else -12), d * ST * .9, .22, 0)); EV.append((b * 16 + s, d, [0, 1, 1, 2, 3, 2][n] if s % 4 else [0, 0, 1, 2, 2, 3][n], who))
def ogg(x, y): subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'libvorbis', '-q:a', '5', p(x)], input=(np.tanh(y) * .9).astype('f4').tobytes(), check=True)
ogg(f'songs/{SONG}/Inst.ogg', inst); ogg(f'songs/{SONG}/Voices-{ID}-rival.ogg', vo['r']); ogg(f'songs/{SONG}/Voices-{ID}-hero.ogg', vo['h'])
for n, m in (('Three', 69), ('Two', 69), ('One', 69), ('GO', 81)): ogg(f'shared/sounds/gameplay/countdown/{ID}/intro{n}.ogg', tone(m, .25, .3))
ogg(f'sounds/{ID}/boost.ogg', np.concatenate([tone(m, .07, .3) for m in (69, 76, 81, 88)]))
# ---------------------------------------------------------------- chart
def notes(diff):
    o = []; last = -99
    for s, d, l, w in EV:
        if w == 'h' and diff != 'hard' and s - last < (4 if diff == 'easy' else 2): continue
        if w == 'h': last = s
        n = {'t': round(s * ST * 1000, 3), 'd': l + (4 if w == 'r' else 0), 'l': round((d - 1) * ST * 1000, 3) if d >= 4 else 0}
        if w == 'h' and s % 32 == 0: n['k'] = f'{ID}-special'
        o.append(n)
    return sorted(o, key=lambda n: (n['t'], n['d']))
E = [{'t': 0, 'e': 'FocusCamera', 'v': {'char': 1}}, {'t': 0, 'e': 'SetCameraBop', 'v': {'rate': 4, 'intensity': 1}}]
for b in range(2, BARS - 2, 2): E.append({'t': round((b * 16 - 2) * ST * 1000, 3), 'e': 'FocusCamera', 'v': {'char': 1 if (b - 2) // 2 % 2 == 0 else 0, 'duration': 6, 'ease': 'quad', 'easeDir': 'Out'}})
E.append({'t': round(10 * 16 * ST * 1000, 3), 'e': f'{CL}Flash', 'v': {'strength': .6}}); E.sort(key=lambda e: e['t'])
DF = ['easy', 'normal', 'hard']
J(f'data/songs/{SONG}/{SONG}-chart.json', {'version': '2.0.0', 'scrollSpeed': dict(zip(DF, (1.5, 1.9, 2.4))), 'events': E, 'notes': {d: notes(d) for d in DF}, 'generatedBy': 'new_mod.py'})
J(f'data/songs/{SONG}/{SONG}-metadata.json', {'version': '2.2.4', 'songName': A.title + ' 1', 'artist': 'me', 'charter': 'me', 'timeFormat': 'ms', 'timeChanges': [{'t': 0, 'b': 0, 'bpm': A.bpm, 'n': 4, 'd': 4, 'bt': [4, 4, 4, 4]}], 'offsets': {'instrumental': 0, 'vocals': {}}, 'generatedBy': 'new_mod.py',
    'playData': {'songVariations': [], 'difficulties': DF, 'characters': {'player': f'{ID}-hero', 'girlfriend': f'{ID}-friend', 'opponent': f'{ID}-rival', 'instrumental': '', 'altInstrumentals': [], 'opponentVocals': [f'{ID}-rival'], 'playerVocals': [f'{ID}-hero']}, 'stage': f'{ID}Stage', 'noteStyle': ID, 'ratings': {'easy': 1, 'normal': 2, 'hard': 4}, 'album': 'volume1', 'previewStart': 0, 'previewEnd': 15000}})
im = Image.open(p(f'shared/images/{ID}/go.png')); im.save(p(f'images/storymenu/titles/{ID}.png'))
J(f'data/levels/{ID}.json', {'version': '1.0.0', 'name': A.title, 'titleAsset': f'storymenu/titles/{ID}', 'background': '#F9CF51', 'visible': True, 'songs': [SONG], 'props': []})
J('_polymod_meta.json', {'title': A.title, 'description': 'Mod created with the fnf-vslice-modding skill', 'contributors': [{'name': 'me', 'role': 'Author'}], 'api_version': '0.8.2', 'mod_version': '0.1.0', 'license': 'Apache-2.0'})
# ---------------------------------------------------------------- scripts
T(f'scripts/notekinds/{ID}.hxc', f"""
import funkin.play.notes.notekind.NoteKind;

/** Special note: uses the "{ID}-special" note style. What happens when it is hit lives in the module. */
class {CL}SpecialNoteKind extends NoteKind
{{
  public function new()
  {{
    super('{ID}-special', 'Special', '{ID}-special');
  }}
}}
""")
T(f'scripts/events/{ID}.hxc', f"""
import flixel.util.FlxColor;
import funkin.Preferences;
import funkin.play.PlayState;
import funkin.play.event.SongEvent;

/** Custom chart event: camera flash. */
class {CL}FlashSongEvent extends SongEvent
{{
  public function new()
  {{
    super('{CL}Flash');
  }}

  override function handleEvent(data:SongEventData):Void
  {{
    var ps = PlayState.instance;
    if (ps == null || !Preferences.flashingLights) return;
    var strength:Float = data.getFloat('strength');
    ps.camGame.flash(0xFFFFFFFF, 0.5 * strength);
    ps.camGame.shake(0.006 * strength, 0.3);
  }}

  override function getTitle():String
  {{
    return '{HX}: flash';
  }}

  override function getEventSchema():SongEventSchema
  {{
    return [
      {{
        name: 'strength',
        title: 'Strength',
        defaultValue: 1.0,
        step: 0.1,
        type: 'float'
      }}
    ];
  }}
}}
""".replace('import flixel.util.FlxColor;\n', ''))
T(f'scripts/modules/{ID}.hxc', f"""
import flixel.FlxG;
import flixel.tweens.FlxTween;
import funkin.Conductor;
import funkin.audio.FunkinSound;
import funkin.graphics.FunkinSprite;
import funkin.modding.module.Module;
import funkin.play.PlayState;
import funkin.util.TouchUtil;

/**
 * Example mechanic: BOOST. Each special note charges one mark; with 3 marks,
 * SPACE (or tapping the marks on mobile) gives 8 beats of double score.
 */
class {CL}Module extends Module
{{
  var enabled:Bool = false;
  var ready:Bool = false;
  var charges:Int = 0;
  var endsAt:Float = -1;
  var marks:Array<Dynamic> = [];

  function new()
  {{
    super('{ID}-mechanic', 1);
  }}

  override function onSongLoaded(event:SongLoadScriptEvent):Void
  {{
    super.onSongLoaded(event);
    // Modules live for the whole game: forget the previous song's sprites.
    marks = [];
    ready = false;
    charges = 0;
    endsAt = -1;
    enabled = (event.id == '{SONG}');
  }}

  override function onSongRetry(event:SongRetryEvent):Void
  {{
    super.onSongRetry(event);
    charges = 0;
    endsAt = -1;
    paint();
  }}

  function build():Void
  {{
    var ps = PlayState.instance;
    ready = true;
    for (i in 0...3)
    {{
      var m = new FunkinSprite(FlxG.width / 2 - 66 + i * 46, FlxG.height * 0.78);
      m.makeSolidColor(38, 18, 0xFFFFD24A);
      m.scrollFactor.set(0, 0);
      m.zIndex = 900;
      m.cameras = [ps.camHUD];
      ps.add(m);
      marks.push(m);
    }}
    ps.refresh();
    paint();
  }}

  function paint():Void
  {{
    for (i in 0...marks.length) marks[i].alpha = (i < charges) ? 1 : 0.25;
  }}

  override function onUpdate(event:UpdateScriptEvent):Void
  {{
    super.onUpdate(event);
    var ps = PlayState.instance;
    if (!enabled || ps == null) return;
    if (!ready)
    {{
      if (ps.camHUD != null && ps.currentStage != null) build();
      return;
    }}
    if (ps.isInCutscene || ps.isGameOverState) return;

    var tapped:Bool = TouchUtil.justPressed && TouchUtil.overlaps(marks[1], ps.camHUD);
    if ((FlxG.keys.justPressed.SPACE || tapped || ps.isBotPlayMode) && charges >= 3)
    {{
      charges = 0;
      endsAt = Conductor.instance.songPosition + Conductor.instance.beatLengthMs * 8;
      FunkinSound.playOnce(Paths.sound('{ID}/boost'), 0.8);
      for (m in marks) FlxTween.tween(m, {{alpha: 0.25}}, Conductor.instance.beatLengthMs * 8 / 1000);
    }}
  }}

  override function onNoteHit(event:HitNoteScriptEvent):Void
  {{
    super.onNoteHit(event);
    if (!enabled || event.note == null || !event.note.noteData.getMustHitNote()) return;
    if (event.note.kind == '{ID}-special' && charges < 3)
    {{
      charges += 1;
      paint();
    }}
    if (Conductor.instance.songPosition < endsAt) event.score = event.score * 2;
  }}
}}
""")
print('Mod created in', D, '· song', SONG)
