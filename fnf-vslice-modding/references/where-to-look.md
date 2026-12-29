# Where to look

Checked against Funkin' **0.8.7** (December 2026). The game accepts mods with `api_version` `>=0.8.0 <0.9.0`; confirm it in `source/funkin/modding/PolymodHandler.hx` (`API_VERSION_RULE`) if there is a new version.

## Clone what you need

```bash
mkdir fnf && cd fnf
git clone --depth 1 https://github.com/FunkinCrew/Funkin funkin
git clone --depth 1 https://github.com/FunkinCrew/funkin-modding-docs
git clone --depth 1 https://github.com/FunkinCrew/flixel
git clone --depth 1 https://github.com/FunkinCrew/flixel-addons
# The assets weigh 2.5 GB: download only the official data and scripts
git clone --depth 1 --filter=blob:none --sparse https://github.com/FunkinCrew/funkin.assets
git -C funkin.assets sparse-checkout set preload/data preload/scripts preload/shaders
```

`check_hxc.js` uses `FNF_SRC=<that folder>`. With no network, work from this skill's references and say so.

The PC download can be older than the latest tag. Clone the person's version: `--branch v0.8.6`. The version is on the first line of the crash report.

## What each repository holds

| Repository | What for |
|---|---|
| `FunkinCrew/Funkin` | Game code (Haxe). The truth about fields, events and order |
| `FunkinCrew/funkin.assets` | Official assets. `preload/scripts/**.hxc` are the best examples |
| `FunkinCrew/funkin-modding-docs` | Official manual. Web: https://funkincrew.github.io/funkin-modding-docs/ |
| `FunkinCrew/polymod` | Mod loader and `.hxc` class interpreter |
| `FunkinCrew/flixel`, `flixel-addons` | FlxSprite, FlxTween, FlxCamera, FlxRuntimeShader |

## Question → file (in `funkin/source/funkin/`)

| Question | File |
|---|---|
| Which events exist and what they carry | `modding/events/ScriptEvent.hx`, `modding/IScriptedClass.hx` |
| Order in which modules, song, notes and stage are notified | `play/PlayState.hx` → `dispatchEvent` |
| What the game blocks in scripts | `modding/PolymodHandler.hx` → `buildImports` |
| Fields of each JSON | `data/song/SongData.hx`, `data/character/CharacterData.hx`, `data/stage/StageData.hx`, `data/notestyle/NoteStyleData.hx`, `data/story/level/LevelData.hx`, `data/dialogue/` |
| Health, hit windows, score | `util/Constants.hx`, `play/scoring/Scoring.hx` |
| Position of arrows and notes | `play/notes/Strumline.hx`, `StrumlineNote.hx`, `NoteSprite.hx`, `SustainTrail.hx` |
| Animations, dancing, singing, character camera | `play/character/BaseCharacter.hx`, `play/stage/Bopper.hx` |
| Stage props | `play/stage/Stage.hx` |
| Chart events (FocusCamera, ZoomCamera…) | `play/event/*.hx` |
| Custom notes | `play/notes/notekind/NoteKind.hx` |
| Videos and dialogue | `play/cutscene/VideoCutscene.hx`, `play/cutscene/dialogue/` |
| Death, pause and results screens | `play/GameOverSubState.hx`, `PauseSubState.hx`, `ResultState.hx` |
| Menus and custom states | `ui/MusicBeatState.hx`, `ui/mainmenu/`, `ui/freeplay/`, `ui/story/` |
| Paths and prefixes | `Paths.hx` |

## Official examples (`funkin.assets/preload/scripts/`)

| I want… | Look at |
|---|---|
| Notes with their own rules | `notekinds/2hot.hxc`, `notekinds/blazin.hxc` |
| A video before the song | `songs/2hot.hxc`, `songs/darnell.hxc` |
| Dialogue before the song | `songs/roses.hxc` |
| An in-engine cutscene | `songs/eggnog.hxc` |
| A character with extra parts | `characters/nene.hxc`, `characters/otis-speaker.hxc` |
| A stage with a shader | `stages/` and `shaders/BuildingEffectShader.hxc` |

Copy the pattern, not the content: the code is Apache 2.0, the assets have their own license (`funkin.assets/LICENSE.md`).

## Manual chapters (`funkin-modding-docs/src/`)

`01` basics · `02` songs and weeks · `03` characters · `04` stages · `06` note styles · `09` migration · `10` appending and merging files · `21` scripted classes (songs, videos, dialogue, notes, events) · `30` modules · `31` shaders. Modules and shaders are thinly documented: go to the code.

## Inside the game

Chart, character and stage editors: debug menu (`~` or the key configured in the main menu). `F5` reloads mods without closing the game. The console shows script errors.
