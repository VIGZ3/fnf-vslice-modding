# Other engines

V-Slice by default: it is the official one and still active. Use another only if the person asks for it or their mod is already built there.

| Engine | Status and use | Where to look |
|---|---|---|
| **Psych Engine** | Repository archived (read-only) since March 31, 2025. A huge number of mods and tutorials. Lua and HScript | https://github.com/ShadowMario/FNF-PsychEngine and its `/wiki` |
| **Codename Engine** | Successor to Yoshi Engine. HScript (`hscript-improved`), data in XML | https://github.com/CodenameCrew/CodenameEngine · https://codename-engine.com |

The formats are **not** compatible. Signs that tell you which engine something is from:

| You see… | It is |
|---|---|
| `function onCreate()` in `.lua`, `makeLuaSprite`, `doTweenX`, `mods/weeks/*.json` | Psych |
| `characters/*.json` with `"image"`, `"anim"`, `"indices"`, `"sing_duration"` | Psych |
| Chart `{"song":{"notes":[{"sectionNotes":…}]}}` | Legacy format or Psych |
| Characters and stages in `.xml`, `data/` + `songs/<id>/charts/` | Codename |
| `_polymod_meta.json`, `.hxc`, `data/songs/<id>/<id>-metadata.json` | V-Slice |

## Migrating from Psych to V-Slice

1. **Chart**: each `sectionNotes` entry is `[ms, lane, length, kind]`. If `mustHitSection` is false, lanes 0-3 belong to the opponent. In V-Slice the player is always 0-3 and the opponent 4-7. In Psych 1.0 (`"format": "psych_v1"`) the lanes are already fixed. Compare against the audio before accepting it. The game's chart editor imports the legacy format.
2. **Character**: `image` → `assetPath`; `animations[].anim` → `name`; `name` → `prefix`; `fps` → `frameRate`; `loop` → `looped`; `offsets` unchanged; `sing_duration` (steps) → `singTime`; `position` is set in the stage; `flip_x` → `flipX`.
3. **Stage** `.lua`: each `makeLuaSprite` + `setScrollFactor` + `scaleObject` becomes a prop; `addLuaSprite(x, true)` means in front of the characters (high `zIndex`).
4. **Lua → hxc**: there is no translator. `onUpdate` → `onUpdate`, `goodNoteHit` → `onNoteHit` with `getMustHitNote()`, `noteMiss` → `onNoteMiss`, `onBeatHit` → `onBeatHit`, `triggerEvent` → custom event. Rewrite the idea with the recipes in `scripts.md`.
5. **Audio**: a single `Voices.ogg` → `Voices-<player>.ogg` and `Voices-<opponent>.ogg`. If they can't be separated, put the mix in the player's.

Ask the author for permission before porting someone else's mod, and keep the credits.
