# Test bench

`scripts/bench/` translates the `.hxc` files to JavaScript and runs them on an imitation of the engine in WebGL (`engine.js`: sprites, animations, tweens, audio, shaders; `game.js`: `PlayState`, arrows, camera, dialogue, death). It uses the same position, judgement and camera formulas as game version 0.8.7.

```bash
python3 scripts/bench/run.py <mod> <out> [--difficulty easy|normal|hard] [--story] [--fail]
```

It needs `node`, `ffmpeg`, Pillow, Playwright for Python and Chrome or Chromium. Without a browser, `build.py` leaves a folder anyone can open: `python3 -m http.server -d <out>`. `?bot` plays by itself.

It warns about: exceptions in scripts, missing animations, sounds, textures and events, misspelled or `NaN` shader uniforms, and tweens on missing fields. The `*.jpg` screenshots show alignment, layers and framing: **open them**.

## What it doesn't cover

- It is not the game. An `.hxc` that is valid here can fail there because of Polymod's rules: run `check_hxc.js` too.
- Only the mod's own assets. Characters, stages or note styles from the base game trigger warnings; test those songs with stand-ins.
- `animateatlas` characters, stickers, Freeplay, the real results screen, variations, BPM changes and `customPositionData` mode are not imitated.
- `onSongLoaded` arrives here before the stage is created; in the game it arrives after. Don't rely on it inside a `Stage`.
- If the mod uses the game's `bf` and `gf`, copy the mod to another folder and add placeholder characters with those ids there. Don't put them in the mod.
- If you use a class that is missing, you'll see `HX.X is not a constructor`: add a short imitation in `engine.js` or `game.js` after reading the real class.

## Turning it into a web demo

`engine.js` + `game.js` + `data.js` + `scripts.js` work without the game: with a custom interface (`ui.js`) and touch buttons you can show the mod on a phone. Halve the atlases (`--scale .5`), use MP3 (Safari doesn't open every OGG) and merge short effects into one file.

## Moving strumlines, speed and window

- Changing `playerStrumline.x/y` from a script also moves arrows, notes and holds, as in the game.
- The base event `ScrollSpeed` works with every field (`scroll`, `duration`, `ease`, `easeDir`, `strumline`, `absolute`) and the game's defaults.
- `FlxG.stage.window` is a simulated window: `HX.WINDOW` stores position, title and the history in `log`. Check that it returns to its place and restores the title on death, retry, pause and song change. In the real game, check for `null` and `fullscreen` before moving it.

## Custom death, videos and sprite shaders

- `GameOverSubState.instance` exists during death (`boyfriend`, `isEnding`, `add`), so custom deaths can be tested. The bench's camera zooms in more than the game's.
- A sprite with `shader = new FlxRuntimeShader(...)` is drawn with it. `sprite.frame.frame` and `sprite.graphic` give the crop inside the atlas.
- Videos last zero seconds by default. To test sprites on top of one: `window.SIMV={'name':seconds}`; `VideoCutscene.isPlaying()` respects it. `window.SIMC` changes the background color, for compositing over the real video.
