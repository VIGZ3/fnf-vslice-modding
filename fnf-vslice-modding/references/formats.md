# Folders and JSON

Contents: [Tree](#tree) · [Versions](#versions) · [Song](#song) · [Chart](#chart) · [Character](#character) · [Stage](#stage) · [Note style](#note-style) · [Dialogue](#dialogue) · [Week](#week) · [Atlas](#sparrow-atlas)

The fastest way to get correct examples: run `python3 scripts/new_mod.py` and read what it generates.

## Tree

```
mymod/
  _polymod_meta.json              title, description, contributors, api_version "0.8.2", mod_version, license
  _polymod_icon.png               optional
  data/songs/<id>/<id>-metadata.json  and  <id>-chart.json     (variation: <id>-metadata-erect.json)
  data/characters/<id>.json       data/stages/<id>.json      data/notestyles/<id>.json
  data/levels/<id>.json           data/dialogue/{conversations,speakers,boxes}/<id>.json
  images/icons/icon-<id>.png      450x150: normal, losing, winning. Faces right
  images/storymenu/titles/<id>.png
  shared/images/characters/<id>.png + .xml
  songs/<id>/Inst.ogg             songs/<id>/Voices-<characterId>.ogg
  music/<key>/<key>.ogg + <key>-metadata.json           menu music
  sounds/**.ogg                   shared/sounds/**.ogg
  videos/videos/<name>.mp4        H.264 + AAC, 1280x720
  shaders/<name>.frag             scripts/**.hxc   (any subfolder)
```

`images/` and `shared/images/` are searched automatically; every other path is literal. OGG Vorbis only: no MP3 or WAV.

## Versions

| File | version |
|---|---|
| character, stage, week, speaker, conversation | 1.0.0 |
| note style, dialogue box | 1.1.0 |
| song metadata | 2.2.4 |
| chart, music metadata | 2.0.0 |

## Song

```json
{ "version": "2.2.4", "songName": "Spark", "artist": "…", "charter": "…", "timeFormat": "ms",
  "timeChanges": [{ "t": 0, "b": 0, "bpm": 150, "n": 4, "d": 4, "bt": [4,4,4,4] }],
  "offsets": { "instrumental": 0, "vocals": {} },
  "playData": {
    "songVariations": [], "difficulties": ["easy","normal","hard"], "ratings": {"easy":1,"normal":3,"hard":5},
    "characters": { "player": "axel", "girlfriend": "tapi", "opponent": "ember",
                    "playerVocals": ["axel"], "opponentVocals": ["ember"], "instrumental": "", "altInstrumentals": [] },
    "stage": "village", "noteStyle": "funkin", "album": "volume1", "previewStart": 0, "previewEnd": 15000 },
  "generatedBy": "…" }
```

`offsets.vocals` is keyed by character id, in milliseconds.

## Chart

```json
{ "version": "2.0.0", "scrollSpeed": { "normal": 2.1 },
  "events": [{ "t": 0, "e": "FocusCamera", "v": { "char": 1, "duration": 6, "ease": "quad", "easeDir": "Out" } }],
  "notes": { "normal": [{ "t": 6400, "d": 5, "l": 0, "k": "optional-kind" }] } }
```

- `t` and `l` in ms. `d`: 0-3 player (left, down, up, right), 4-7 opponent.
- Notes sorted by `t`. `l` is the hold note's length; 0 for a tap note.
- Event `duration` is in **steps** (sixteenth notes), not seconds.

| Event | Values |
|---|---|
| FocusCamera | `char` 0 player, 1 opponent, 2 girlfriend, -1 position; `x` `y` offset; `duration` `ease` `easeDir`. Without `ease` it uses the classic follow |
| ZoomCamera | `zoom`, `duration`, `mode` "stage" (relative) or "direct", `ease` ("INSTANT" is valid), `easeDir` |
| SetCameraBop | `rate` in beats, `intensity` 1 = normal |
| PlayAnimation | `target` "bf"/"dad"/"gf" or a prop name, `anim`, `force` |
| ScrollSpeed | `scroll` (default 1), `duration` 4, `ease`, `easeDir`, `strumline` "both"/"player"/"opponent", `absolute` false = multiplies the chart's speed |
| SetHealthIcon, SetTargetBopSpeed | see `play/event/` |

## Character

```json
{ "version": "1.0.0", "name": "Axel", "renderType": "multisparrow", "assetPath": "characters/axel/basic",
  "startingAnimation": "idle", "singTime": 8, "danceEvery": 2, "offsets": [0,0], "cameraOffsets": [0,0],
  "healthIcon": { "id": "axel" }, "flipX": true, "death": { "cameraOffsets": [0,0], "cameraZoom": 1.15 },
  "animations": [
    { "name": "idle", "prefix": "idle0" },
    { "name": "singLEFT", "prefix": "singLEFT0" },
    { "name": "singLEFT-hold", "prefix": "singLEFT-hold0", "looped": true, "frameRate": 16 },
    { "name": "singLEFTmiss", "prefix": "singLEFTmiss0", "assetPath": "characters/axel/extra" } ] }
```

- `renderType`: `sparrow` (one sheet), `multisparrow` (several, `assetPath` per animation), `packer`, `animateatlas`, `multianimateatlas`.
- Animations: `idle` or `danceLeft`+`danceRight`; `sing{LEFT,DOWN,UP,RIGHT}`; suffixes `-hold` (chains by itself), `miss`, `-end`; `firstDeath`, `deathLoop`, `deathConfirm` for the player; `combo50`, `drop30`, `cheer`, `sad` for the girlfriend.
- `singTime` is in steps. Giving every frame the same `frameWidth/frameHeight` saves you from tuning `offsets` by hand.

## Stage

```json
{ "version": "1.0.0", "name": "Village", "cameraZoom": 0.85,
  "props": [
    { "name": "sky", "assetPath": "village/sky", "position": [-544,-459], "scale": [2,2], "zIndex": 0, "scroll": [0.15,0.15] },
    { "name": "crowd", "assetPath": "village/crowd", "position": [528,749], "scale": [1,1], "zIndex": 30,
      "scroll": [0.92,0.92], "danceEvery": 1, "startingAnimation": "idle", "animations": [{ "name": "idle", "prefix": "bop0" }] } ],
  "characters": {
    "bf":  { "zIndex": 300, "position": [1643,1258], "scale": 1, "cameraOffsets": [-223,-97] },
    "dad": { "zIndex": 200, "position": [917,1193],  "scale": 1, "cameraOffsets": [223,-82] },
    "gf":  { "zIndex": 100, "position": [1280,1120], "scale": 0.86, "cameraOffsets": [0,-4] } } }
```

- A character's `position` = their **feet** (bottom center of the frame). A prop's = top left corner.
- A static prop doesn't need `animations`; if you include it, leave it empty.
- `assetPath` `"#FF00FF"` paints a solid rectangle with `scale` as its size.
- With `scroll` s, a prop must be placed `(camera_center)·(1−s)` further along to line up when the camera is centered.

## Note style

`assets`: `note`, `noteStrumline`, `holdNote`, `noteSplash`, `holdNoteCover`, `countdown{Three,Two,One,Go}`, `judgement{Sick,Good,Bad,Shit}`, `comboNumber0..9`. Whatever is missing comes from `fallback` (`"funkin"`), **except `holdNoteCover`**, which you must define or disable. A note kind can use its own note style that only changes `note`.

- `holdNote.assetPath` takes no `shared:` and is a strip of 8 columns: body and tail for each direction.
- `holdNoteCover`: `{ "assetPath": "", "offsets": [x,y], "data": { "enabled": true, "left": { "assetPath": "shared:mymod/cover-left", "start": {"prefix":"start-left0"}, "hold": {…}, "end": {…} }, … } }`. The game merges the four sheets: frame names must differ between directions.
- Paths: `shared:x/y` → `shared/images/x/y`; `default:x/y` → `images/x/y`.

## Dialogue

- Speaker: `assetPath`, `offsets` from the center of the screen, `animations` (one per emotion).
- Box: `offsets` [-640,-360] puts the corner at (0,0) and makes `text.offsets` screen coordinates.
- Conversation: `backdrop` {type solid, color "#AARRGGBB", fadeTime}, `music` {asset, fadeTime, looped}, `outro` {type fade, fadeTime}, `dialogue`: [{speaker, speakerAnimation, box, boxAnimation, text: ["…"], speed}].
- The "Pixel Arial 11 Bold" font lacks proper `¡ ¿ á ñ` glyphs: use "VCR OSD Mono" for Spanish and other accented languages (it has no em dash).
- Text typing plays `sounds/pixelText.ogg`; include it if you want to change it.

## Week

`{ "version":"1.0.0", "name":"…", "titleAsset":"storymenu/titles/x", "background":"#F9CF51", "visible":true, "songs":["a","b"], "props":[{ "assetPath":"storymenu/props/x", "scale":1, "danceEvery":1, "offsets":[0,0], "animations":[…] }] }`

## Sparrow atlas

```xml
<TextureAtlas imagePath="basic.png">
  <SubTexture name="idle0000" x="0" y="0" width="300" height="410" frameX="-40" frameY="-22" frameWidth="420" frameHeight="460"/>
</TextureAtlas>
```

`frameX/frameY` are negative: the amount trimmed from the left and the top. `scripts/voxel/engine.py` (`atlas`) and `new_mod.py` already handle it. `scripts/quantize.py *.png` cuts the weight to a quarter using 256 colors; the official game also uses palette PNGs.
