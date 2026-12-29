#!/usr/bin/env python3
"""Validates a V-Slice mod without opening the game: JSON, asset paths, animation prefixes, charts, vocals and videos.

Usage:  python3 validate_mod.py <mod_folder> [--base <clone of FunkinCrew/funkin.assets>]
With --base, whatever is not in the mod is looked up in the official assets (characters, stages, note styles).
"""
import sys, os, re, json, argparse, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument('mod'); ap.add_argument('--base'); A = ap.parse_args()
R = [A.mod] + ([A.base] if A.base else [])
BASE_IMG = bool(A.base) and any(f.endswith('.png') for r, _, fs in os.walk(A.base) for f in fs)
E, W, OK = [], [], [0]
error = lambda f, m: E.append(f'{f}: {m}'); warn = lambda f, m: W.append(f'{f}: {m}')
OFFICIAL = {'FocusCamera','ZoomCamera','SetCameraBop','PlayAnimation','ScrollSpeed','SetHealthIcon','SetTargetBopSpeed'}
DIRS = ['LEFT','DOWN','UP','RIGHT']

class checking:
    """A missing field or one with an odd type is recorded as an error of that file, without stopping the check."""
    def __init__(s, f): s.f = f
    def __enter__(s): pass
    def __exit__(s, t, x, tb):
        if t is None or not issubclass(t, (KeyError, TypeError, AttributeError, ValueError, IndexError)): return False
        while tb.tb_next and tb.tb_next.tb_frame.f_code.co_filename == __file__: tb = tb.tb_next
        import linecache; q = linecache.getline(__file__, tb.tb_lineno).strip()
        error(s.f, f'missing field "{x.args[0]}"' if t is KeyError else f'a field is empty (null) or has the wrong type. Check of this file stopped at: {q[:90]}'); return True

def find(rel):
    for r in R:
        p = os.path.join(r, rel)
        if os.path.exists(p): return p
def load(rel):
    p = find(rel)
    if not p: return None
    try: return json.load(open(p, encoding='utf-8'))
    except Exception as x: error(rel, f'invalid JSON: {x}')
def img(f, path, notestyle=False, what='image'):
    """images/ and shared/images/. The 'shared:' prefix is only understood in note styles and Animate atlases."""
    if path is None: return None
    if ':' in path:
        lib, path = path.split(':', 1)
        if not notestyle: error(f, f'"{lib}:" is not allowed here; write just "{path}"')
        c = [f'{lib}/images/{path}.png'] if lib != 'default' else [f'images/{path}.png']
    else: c = [f'images/{path}.png', f'shared/images/{path}.png']
    for q in c:
        p = find(q)
        if p: OK[0] += 1; return p
    base = [find(q[:-4]) for q in c]
    if any(base): return None  # folder: Animate atlas
    if A.base and not notestyle and not BASE_IMG:   # partial clone (data and scripts only): no way to know if the image belongs to the game
        return warn(f, f'{what} is not in the mod: {path} (base game? this --base has no images, so it could not be checked)')
    (error if A.base or notestyle else warn)(f, f'{what} not found in the mod: {path}' + ('' if A.base else ' (from the base game? use --base)'))
_x = {}
def names(png):
    if not png: return None
    if png not in _x:
        x = png[:-3] + 'xml'
        try: _x[png] = [t.get('name') for t in ET.parse(x).getroot().iter('SubTexture')] if os.path.exists(x) else None
        except Exception as e: error(os.path.basename(x), f'invalid XML: {e}'); _x[png] = None
    return _x[png]
def anims(f, png, L, defpng=None):
    for a in L or []:
        p = png
        if a.get('assetPath'): p = img(f, a['assetPath'])
        n = names(p); q = a.get('prefix')
        if n is None or q is None: continue
        c = [x for x in n if x.startswith(q)]
        if not c: error(f, f'animation "{a.get("name","")}": no frame starts with "{q}"')
        elif len({re.sub(r"\d+$", "", x) for x in c}) > 1: error(f, f'ambiguous prefix "{q}": it matches {sorted({re.sub(chr(92)+"d+$","",x) for x in c})}. End it with 0 ("{q}0")')
        else: OK[0] += 1
def listing(d): 
    p = os.path.join(A.mod, 'data', d)
    return sorted(f[:-5] for f in os.listdir(p) if f.endswith('.json')) if os.path.isdir(p) else []

m = load('_polymod_meta.json')
if not m: error('_polymod_meta.json', 'missing from the mod root')
else:
    for k in ('title', 'api_version', 'mod_version'):
        if k not in m: error('_polymod_meta.json', f'missing "{k}"')
scr = ''
strip_comments = lambda x: re.sub(r'/\*.*?\*/|^\s*//[^\n]*', '', x, flags=re.S | re.M)
for r, _, fs in os.walk(A.mod):
    for f in fs:
        if f.endswith('.hxc'): scr += strip_comments(open(os.path.join(r, f), encoding='utf-8').read()) + '\n'
KINDS = set(re.findall(r"extends\s+NoteKind\b.*?super\(\s*['\"]([^'\"]+)['\"]", scr, re.S)); EV = set(re.findall(r"extends\s+SongEvent\b.*?super\(\s*['\"]([^'\"]+)['\"]", scr, re.S))

for c in listing('characters'):
    with checking(f'data/characters/{c}.json'):
        f = f'data/characters/{c}.json'; d = load(f)
        if not d: continue
        t = d.get('renderType', 'sparrow')
        if t in ('sparrow', 'multisparrow', 'packer'): anims(f, img(f, d['assetPath']), d['animations'])
        N = {a['name'] for a in d['animations']}
        if not ({'idle'} <= N or {'danceLeft', 'danceRight'} <= N): error(f, 'missing "idle" (or danceLeft and danceRight)')
        if d.get('startingAnimation', 'idle') not in N: error(f, f'startingAnimation does not exist: {d.get("startingAnimation")}')
        if 'singLEFT' in N and not all('sing' + x in N for x in DIRS): error(f, 'missing singing animations')
        if d.get('flipX') and 'singLEFTmiss' not in N: warn(f, 'the player has no miss animations (singLEFTmiss…)')
        ic = (d.get('healthIcon') or {}).get('id', c)
        if not find(f'images/icons/icon-{ic}.png'): warn(f, f'no icon at images/icons/icon-{ic}.png')
for s in listing('stages'):
    with checking(f'data/stages/{s}.json'):
        f = f'data/stages/{s}.json'; d = load(f)
        if not d: continue
        V = set()
        for p in d.get('props', []):
            if p.get('name') in V: error(f, f'two props are named "{p["name"]}"')
            V.add(p.get('name')); a = p.get('assetPath', '')
            if not a.startswith('#'):
                g = img(f, a); anims(f, g, p.get('animations'))
            if p.get('startingAnimation') and p['startingAnimation'] not in {a['name'] for a in p.get('animations', [])}: error(f, f'startingAnimation of "{p.get("name")}" does not exist')
        for q in ('bf', 'dad', 'gf'):
            if q not in d.get('characters', {}): error(f, f'missing characters.{q}')
def an_ns(f, png, o):
    if isinstance(o, dict):
        if o.get('assetPath'): png = img(f, o['assetPath'], True)
        if 'prefix' in o: anims(f, png, [{'name': '', 'prefix': o['prefix']}])
        else: [an_ns(f, png, v) for v in o.values()]
    elif isinstance(o, list): [an_ns(f, png, v) for v in o]
for n in listing('notestyles'):
    with checking(f'data/notestyles/{n}.json'):
        f = f'data/notestyles/{n}.json'; d = load(f)
        for k, a in (d or {}).get('assets', {}).items(): an_ns(f, img(f, a.get('assetPath') or None, True, k), a.get('data') or {})
        hc = (d or {}).get('assets', {}).get('holdNoteCover'); dd = (hc or {}).get('data') or {}
        if d and 'noteStrumline' in d['assets'] and dd.get('enabled', True) and not any(dd.get(x) for x in ('left', 'down', 'up', 'right')): error(f, 'missing holdNoteCover with left/down/up/right: the game does not use the fallback one and crashes on the first hold note. Define it or set {"assetPath":"","data":{"enabled":false}}')
        px = [((dd.get(x) or {}).get(y) or {}).get('prefix') for x in ('left', 'down', 'up', 'right') for y in ('start', 'hold', 'end')]; px = [q for q in px if q]
        if len(px) != len(set(px)): error(f, 'holdNoteCover repeats prefixes between directions: the game merges the four sheets and they would get mixed up. Use different names')
        for k in ('Three', 'Two', 'One', 'Go'):
            au = (((d or {}).get('assets', {}).get('countdown' + k) or {}).get('data') or {}).get('audioPath')
            if au:
                l, r = au.split(':') if ':' in au else ('', au)
                if not (find(f'{l+"/" if l and l!="default" else ""}sounds/{r}.ogg') or find(f'shared/sounds/{r}.ogg')): error(f, f'no countdown audio: {au}')
for k in ('speakers', 'boxes'):
    for n in listing('dialogue/' + k):
        with checking(f'data/dialogue/{k}/{n}.json'):
            f = f'data/dialogue/{k}/{n}.json'; d = load(f)
            if d: anims(f, img(f, d['assetPath']), d['animations'])
if os.path.isdir(os.path.join(A.mod, 'data/dialogue/boxes')) and not find('sounds/pixelText.ogg'): warn('dialogue', 'the game uses sounds/pixelText.ogg while typing text')
for n in listing('dialogue/conversations'):
    with checking(f'data/dialogue/conversations/{n}.json'):
        f = f'data/dialogue/conversations/{n}.json'; d = load(f)
        if not d: continue
        mu = (d.get('music') or {}).get('asset')
        if mu and not find(f'music/{mu}.ogg'): error(f, f'no music at music/{mu}.ogg')
        for i, l in enumerate(d['dialogue']):
            S = load(f'data/dialogue/speakers/{l["speaker"]}.json'); B = load(f'data/dialogue/boxes/{l["box"]}.json')
            if S is None: error(f, f'line {i+1}: speaker does not exist: {l["speaker"]}')
            elif l['speakerAnimation'] not in {a['name'] for a in S['animations']}: error(f, f'line {i+1}: {l["speaker"]} has no "{l["speakerAnimation"]}"')
            if B is None: error(f, f'line {i+1}: box does not exist: {l["box"]}')
            elif l.get('boxAnimation') and l['boxAnimation'] not in {a['name'] for a in B['animations']}: error(f, f'line {i+1}: the box has no "{l["boxAnimation"]}"')
sd = os.path.join(A.mod, 'data/songs')
for s in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
    for mf in sorted(x for x in os.listdir(os.path.join(sd, s)) if re.match(re.escape(s) + r'-metadata.*\.json$', x)):
        with checking(f'data/songs/{s}/{mf}'):
            va = mf[len(s) + 9:-5]; f = f'data/songs/{s}/{mf}'; d = load(f); c = load(f'data/songs/{s}/{s}-chart{va}.json')
            if not d: continue
            if c is None: error(f, f'missing {s}-chart{va}.json'); continue
            P = d['playData']; ch = P['characters']
            for k in ('player', 'girlfriend', 'opponent'):
                if ch.get(k) and not find(f'data/characters/{ch[k]}.json'): (error if A.base else warn)(f, f'{k}: character {ch[k]} does not exist in the mod')
            if not find(f'data/stages/{P["stage"]}.json'): (error if A.base else warn)(f, f'stage {P["stage"]} does not exist in the mod')
            if not find(f'data/notestyles/{P["noteStyle"]}.json'): (error if A.base else warn)(f, f'note style {P["noteStyle"]} does not exist in the mod')
            if not find(f'songs/{s}/Inst{va}.ogg'): error(f, f'missing songs/{s}/Inst{va}.ogg')
            for v in (ch.get('playerVocals') or [ch.get('player')]) + (ch.get('opponentVocals') or [ch.get('opponent')]):
                if not find(f'songs/{s}/Voices-{v}{va}.ogg'): warn(f, f'no vocals at songs/{s}/Voices-{v}{va}.ogg')
            if d.get('timeChanges', [{}])[0].get('t', 0) > 0: error(f, 'the first timeChange must be at t=0')
            for q in P['difficulties']:
                N = c['notes'].get(q)
                if N is None: error(f, f'the chart has no difficulty {q}'); continue
                if q not in c['scrollSpeed'] and 'default' not in c['scrollSpeed']: error(f, f'no scrollSpeed for {q}')
                u = {}; T = 0
                for n in N:
                    if not 0 <= n['d'] <= 7: error(f, f'{q}: lane outside 0..7 at t={n["t"]}')
                    if n.get('k') and n['k'] not in KINDS: T += 1
                    if abs(u.get(n['d'], -1e9) - n['t']) < 10: error(f, f'{q}: duplicate note at t={n["t"]:.0f}, lane {n["d"]}')
                    u[n['d']] = n['t']
                if [n['t'] for n in N] != sorted(n['t'] for n in N): error(f, f'{q}: notes are not sorted by time')
                if T: warn(f, f'{q}: {T} notes with kinds the mod does not register (from the base game?)')
                j = [n for n in N if n['d'] < 4]; OK[0] += 1; print(f'  {s}{va} {q}: {len(j)} player notes, {len(N)-len(j)} opponent notes')
            for e in c.get('events', []):
                if e['e'] not in OFFICIAL | EV: error(f, f'unregistered event: {e["e"]}')
                if e['e'] == 'PlayAnimation':
                    v = e['v']; k = {'bf': 'player', 'boyfriend': 'player', 'player': 'player', 'dad': 'opponent', 'opponent': 'opponent', 'gf': 'girlfriend', 'girlfriend': 'girlfriend'}.get(v.get('target')); C = load(f'data/characters/{ch.get(k)}.json') if k else None
                    if C and v.get('anim') not in {a['name'] for a in C['animations']}: error(f, f'PlayAnimation: {ch[k]} has no "{v.get("anim")}"')
for n in listing('levels'):
    with checking(f'data/levels/{n}.json'):
        f = f'data/levels/{n}.json'; d = load(f)
        if not d: continue
        img(f, d.get('titleAsset'), what='title')
        for s in d['songs']:
            if not find(f'data/songs/{s}/{s}-metadata.json'): error(f, f'song does not exist: {s}')
        for p in d.get('props', []): anims(f, img(f, p['assetPath']), p.get('animations'))
# assets referenced with literal text in the scripts
for x in set(re.findall(r"Paths\.sound\(\s*'([^']+)'\s*\)", scr)):
    if not (find(f'sounds/{x}.ogg') or find(f'shared/sounds/{x}.ogg')): warn('scripts', f'sound not found: {x}')
for x in set(re.findall(r"Paths\.videos\(\s*'([^']+)'\s*\)", scr)):
    if not (find(f'videos/videos/{x}.mp4') or find(f'videos/{x}.mp4')): error('scripts', f'video not found: videos/videos/{x}.mp4')
for x in set(re.findall(r"Paths\.frag\(\s*'([^']+)'\s*\)", scr)):
    if not find(f'shaders/{x}.frag'): error('scripts', f'shader not found: shaders/{x}.frag')
for x in set(re.findall(r"(?:loadTexture|createSparrow)\((?:[^()']*,)?\s*'([^']+)'\s*\)", scr)): img('scripts', x)
for r, _, fs in os.walk(A.mod):
    for f in fs:
        if f.endswith(('.frag', '.vert')) and any(b > 127 for b in open(os.path.join(r, f), 'rb').read()): error(f, 'the shader has accents or other non-ASCII characters (comments count too): in the game the camera goes black')
        if re.search(r'\.(mp3|wav)$', f): error(f, 'the game only loads .ogg audio')
        if f.endswith('.png'):
            try:
                import struct; b = open(os.path.join(r, f), 'rb').read(24); w, h = struct.unpack('>II', b[16:24])
                if max(w, h) > 8192: error(f, f'{w}x{h} texture: many graphics cards stop at 8192')
                elif max(w, h) > 4096: warn(f, f'{w}x{h} texture: may fail on phones (usual limit 4096)')
            except Exception: pass
for x in dict.fromkeys(W): print('WARNING', x)
for x in dict.fromkeys(E): print('ERROR  ', x)
print(f'{len(set(E))} errors, {len(set(W))} warnings, {OK[0]} checks passed'); sys.exit(1 if E else 0)
