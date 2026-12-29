---
name: fnf-vslice-modding
description: Create, fix and test Friday Night Funkin' mods for the official V-Slice engine (0.8.x) - weeks, songs, charts, characters, stages, note styles, dialogue, cutscenes, menus, events and brand-new mechanics with .hxc scripts (HScript/Polymod). Use it whenever someone mentions FNF, Friday Night Funkin', V-Slice, Funkin' Crew, a mod or week, a chart, an .hxc file, a note style, Polymod or "note mechanics", even if they don't name the engine, to turn a viral clip or meme into a mod (cutting people out, chromatic scales from their voice), and also to migrate from Psych Engine. Use it for any request to create, port, debug or test a Friday Night Funkin' mod, song, chart, character, stage or script, in any language.
---

# Friday Night Funkin' mods in V-Slice

V-Slice is the game's official engine. A mod is a folder with JSON, PNG+XML, OGG and `.hxc` scripts; **nothing gets compiled**. The game is almost never available where you work, so the risk is delivering something that looks right and breaks when opened. This skill ships tools that reduce that risk: a minimal mod generator, a validator, a checker that compares scripts with the real source code, and a test bench that runs the mod's scripts.

Reply in the person's language.

## Workflow

1. **Set the scope** from what they asked for: songs, characters, mechanic. One polished song beats three half-finished ones.
2. **Start from the skeleton**, not from scratch. It already works, and everything you do is replacing pieces:
   ```bash
   python3 scripts/new_mod.py mymod --id myweek --title "My Week" --bpm 150
   ```
   It creates a song with vocals, a chart in 3 difficulties, 3 characters, a stage, a note style, a week, a note kind, an event and a module with an example mechanic.
3. **Check the code, not your memory.** The API changes between versions and almost every tutorial is about Psych Engine, which is a different engine. `references/where-to-look.md` says which repository and file to open for each question.
4. **Replace piece by piece** and validate after each one:
   ```bash
   python3 scripts/validate_mod.py mymod                     # JSON, paths, prefixes, charts
   FNF_SRC=./fnf node scripts/check_hxc.js mymod/scripts     # scripts against the real code
   ```
5. **Run it** in the bench and **look at the screenshots** with Read:
   ```bash
   python3 scripts/bench/run.py mymod out --story    # cutscenes, dialogue and songs
   python3 scripts/bench/run.py mymod out --fail     # death and retry
   ```
   Add `--base` for the official arrows and interface, and use `record.py` to give the person a video of the song being played: see `references/test-bench.md`.
6. **Deliver** a zip with one folder inside and a README: game version, where to copy it (`mods/`) and controls. Say what you checked and what you didn't: the bench imitates the game, it is not the game. Ask them to try it in the real game and ask for their version: the PC download can lag behind the code. If it crashes, ask for the file in `logs/` or `crash/` and clone the exact tag (`--branch v0.8.6`).

## What to read for each task

| Task | File |
|---|---|
| Find a class, an official example or the documentation | `references/where-to-look.md` |
| Write or fix JSON, folders, file names | `references/formats.md` |
| Scripts: mechanics, events, cutscenes, menus, shaders | `references/scripts.md` |
| Characters, stages, notes, atlases, cube-style 3D art | `references/art.md` |
| Compose music, vocals and charts | `references/music-and-charts.md` |
| What known producers do (Kawai Sprite, Saruky, bbpanzu), so a song doesn't sound like filler | `references/producers.md` |
| How the bench works and what it doesn't cover; recording a gameplay video | `references/test-bench.md` |
| Meme mods: turn a clip into characters, chromatics, a cutscene and a stage | `references/meme-mods.md` |
| Psych Engine, Codename or another engine; migrating to V-Slice | `references/other-engines.md` |

Read only what you need.

## The bugs that cost the most time

Almost none of them gives a clear error in the game. The `holdNoteCover` and shader ones came from a mod that passed every test and failed on a real PC.

- **Animation prefixes.** The engine collects every frame that *starts* with the prefix: `singLEFT` also catches `singLEFTmiss0000`. Number frames with 4 digits and end the prefix in `0`: `"singLEFT0"`.
- **`shared:`** is only understood in note styles and Animate characters. In sparrow characters, stages, dialogue and scripts, write the path without a prefix.
- **Vocals**: `songs/<id>/Voices-<characterId>.ogg`, with the character's exact id.
- **Player**: drawn facing left, with `"flipX": true`.
- **Redefining a parent class variable** in a script is forbidden, and an argument with the same name as a field shadows it.
- **Modules live for the whole game.** When the song changes, their sprites are already destroyed: clear the references in `onSongLoaded`, or the second song of the week breaks even though the first one worked.
- **A script that throws an exception may end up disabled.** Check for `null` on everything that comes from `PlayState.instance`.
- **`holdNoteCover` does not use the fallback.** A custom note style without `left/down/up/right` crashes the game on the first hold note (seen in 0.8.4, 0.8.6 and 0.8.7). Define it or turn it off with `"data": {"enabled": false}`.
- **Shaders must be ASCII only, comments included.** One accented letter changes the text's encoding, OpenGL receives an empty shader and the camera goes black, with no error.
- **A forced looping animation freezes the character.** The `PlayAnimation` chart event with `force: true` blocks every other animation until it ends, and a loop never ends. Make it a one-shot with its frames repeated.
- **A melody of even eighth notes at one volume sounds like filler**, no matter how good the samples are. Run `scripts/music/measure.py` on the chart and compare with the official numbers before delivering.
- **Textures** over 4096 px fail on many phones and old graphics cards.

## New mechanics

A good mechanic is understood within two bars, is careful with hands that are already busy, and pulses with the music. Before programming it, answer: what does the player see? What do they press? What do they gain and lose? How much time do they have, in milliseconds? Leave at least 300 ms between an extra action and the next note on easy and normal. Always offer a touch alternative (`TouchUtil`) and respect `Preferences.flashingLights` and `downscroll`.

Pattern: a module that listens to `onNoteHit`/`onUpdate`, a note kind (`NoteKind`) for what gets hit, and an event (`SongEvent`) for what the chart decides. `scripts/new_mod.py` creates all three, already wired together.

## Limits

- All art and music must be original or have a license that allows it. Don't copy sprites, songs or characters from other mods or from the base game into the mod; base game assets are referenced by id and are already installed. `scripts/bench/fetch_base.py` downloads some to preview and record; they never go into the mod, a repository or a delivered file.
- Don't use `sys`, `cpp` or file access in scripts: the game blocks them for security.
