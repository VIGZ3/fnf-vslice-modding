# .hxc scripts

Contents: [Types](#script-types) · [Events](#events) · [Interpreter rules](#interpreter-rules) · [Recipes](#recipes) · [Useful numbers](#useful-numbers) · [Window, modules and Boyfriend](#lessons-on-the-window-modules-and-boyfriend) · [Live cutscenes](#live-cutscenes-instead-of-video) · [Hiding notes](#hiding-or-fading-notes)

An `.hxc` is Haxe interpreted by Polymod. It can sit in any subfolder of `scripts/` and hold several classes. Imports work as in Haxe; `Math`, `Std`, `StringTools`, `FlxG`, `Paths`, `Preferences`, `Constants` and `Assets` are already available in many cases, but importing `flixel.FlxG` does no harm.

## Script types

| Parent class | Import | `super(...)` | Lives for |
|---|---|---|---|
| `Module` | `funkin.modding.module.Module` | `('id', priority)` | The whole game, in every menu |
| `Song` | `funkin.play.song.Song` | `('songId')` | The song |
| `Stage` | `funkin.play.stage.Stage` | `('stageId')` | The song |
| `SparrowCharacter`, `MultiSparrowCharacter`… | `funkin.play.character.…` | `('characterId')` | The song; the type must match `renderType` |
| `NoteKind` | `funkin.play.notes.notekind.NoteKind` | `('id', 'Description', 'notestyle', params, scoreable, 'suffix')` | The song |
| `SongEvent` | `funkin.play.event.SongEvent` | `('EventId')` | The song |
| `MusicBeatState` | `funkin.ui.MusicBeatState` | `()` | While it is the current state |

A NoteKind's `suffix` makes the character use `singLEFT-suffix`.

## Events

Notification order in a song: modules (lowest priority first) → song → chart events → note kinds → stage → dialogue → characters. `event.cancel()` prevents the default action; `event.stopPropagation()` stops the rest from being notified.

| Function | What the event carries |
|---|---|
| `onCreate`, `onDestroy`, `onUpdate` | `event.elapsed` in seconds |
| `onSongLoaded` | `id`, `difficulty`, `notes`, `events` (they can be modified) |
| `onCountdownStart/Step/End` | cancelable |
| `onSongStart`, `onSongEnd`, `onSongRetry`, `onGameOver`, `onPause` | `onSongEnd` is cancelable |
| `onNoteIncoming` | `note`, just created: change its look or position here |
| `onNoteHit` | `note`, `judgement`, `score`, `healthChange`, `isComboBreak`, `doesNotesplash`; cancelable. **Also fires for the opponent's notes** |
| `onNoteMiss` | `note`, `healthChange`, `playSound` |
| `onNoteHoldDrop`, `onNoteGhostMiss` | |
| `onBeatHit`, `onStepHit` | `beat`, `step` |
| `onSongEvent` | `eventData.eventKind`, `getInt/getFloat/getString/getBool('field')` |
| `onStateChangeEnd`, `onSubStateOpenEnd`… | `targetState` |

Is it the player's note? `event.note.noteData.getMustHitNote()`. Lane: `event.note.noteData.getDirection()` (0-3). Kind: `event.note.kind`.

## Interpreter rules

- You can't redefine a parent class variable (`x`, `name`, `id`, `members`, `active`…). Use your own names.
- An argument or local variable named like a class field shadows it. Check your names.
- Always call `super.onX(event)` in what you override; in `buildStage()` and `create()` it is mandatory.
- If a function throws, Polymod logs it and may stop calling it: the script "switches off" without closing the game. Guard against `null`.
- Forbidden: `Sys`, `sys.*`, `cpp.*`, `haxe.Http`, `polymod.*`, `hscript.*`, `funkin.util.macro.*`. `Reflect`, `Type` and `FileUtil` are limited versions.
- `abstract` and `enum abstract` types can't be created with `new` and sometimes don't exist at runtime. Use the number: `blend = 0` is ADD, `9` MULTIPLY; a color is `0xFFRRGGBB`.
- `inline` constants and generics cause trouble: `var a:Array<Dynamic> = []` is the safe form.
- `stage.add(sprite)` copies the group's `scrollFactor` over the sprite's: set `scrollFactor`, `zIndex` and camera **after** `add`, and finish with `refresh()`.
- Notes are recycled. If a note kind changes `angle`, `yOffset` or `alpha`, restore them in `onNoteIncoming` for every note.
- A value that decides which sheet or text to show belongs in the chart event itself rather than being inferred from the song's name.
- `trace()` writes to the game console.
- To create a custom state: `ScriptedMusicBeatState.scriptInit('MyState')` and `FlxG.switchState(function() { return state; })`. If it returns `null`, the script didn't load: keep the original menu.
- The controls are `PlayerSettings.player1.controls` (`UI_UP_P`, `ACCEPT_P`, `BACK_P`…).

## Recipes

**HUD sprite.** Create it once `PlayState.instance` already has `camHUD` and `currentStage` (check in `onUpdate`), not in `onSongLoaded`:

```haxe
var m = new FunkinSprite(x, y);
m.loadTexture('mymod/icon');              // or FunkinSprite.createSparrow(x, y, 'mymod/sheet')
m.scrollFactor.set(0, 0);
m.zIndex = 900;                           // arrows ≈1000, health 800
m.cameras = [PlayState.instance.camHUD];
PlayState.instance.add(m);
PlayState.instance.refresh();             // re-sorts by zIndex
```

**Video or dialogue before the song** (song script). When it finishes, the game calls the countdown again, which is why the flags are needed:

```haxe
override function onCountdownStart(event:CountdownScriptEvent):Void
{
  super.onCountdownStart(event);
  if (!PlayStatePlaylist.isStoryMode) return;
  if (!videoSeen) { videoSeen = true; event.cancel(); VideoCutscene.play(Paths.videos('intro')); return; }
  if (!dialogueSeen) { dialogueSeen = true; event.cancel(); PlayState.instance.camCutscene.visible = true; PlayState.instance.startConversation('my-dialogue'); }
}
```

Set the flags to `false` in `onCreate` and to `true` in `onSongRetry`. For the ending: cancel `onSongEnd` just once and use `VideoCutscene.play(path, CutsceneType.ENDING)`.

**From the video straight into the song**, with no countdown. Rebuild the stage from the video's last frame so the cut is invisible, and add a second of frozen image at the end of the file as a safety net:

```haxe
override function onUpdate(event:UpdateScriptEvent):Void       // song script
{
  super.onUpdate(event);
  if (!direct || !VideoCutscene.isPlaying()) return;
  clock += event.elapsed;
  if (clock >= 10.62) { clock = -9999; VideoCutscene.finishVideo(0.01); }   // by itself it fades from black for 0.5 s
}
// second time through onCountdownStart, after the video:
if (direct) { direct = false; new FlxTimer().start(0.01, function(t:FlxTimer):Void { Countdown.skipCountdown(); }); }
```

`skipCountdown()` only works once the countdown has started, hence the timer. Check `ps.isChartingMode` so the video doesn't play from the chart editor.

**In-engine cutscene**: `event.cancel()`, `ps.isInCutscene = true`, `ps.camHUD.visible = false`; move the camera with `ps.tweenCameraToPosition(x, y, seconds, ease)` and `ps.tweenCameraZoom(zoom, seconds, true, ease)`; chain with `FlxTimer`; at the end `ps.isInCutscene = false; ps.startCountdown();`.

**Uninterruptible animation**: `character.playAnimation('scream', true, true)`. The third argument (`true`) blocks others until it ends; if the animation loops, release it with `canPlayOtherAnims = true`. The `PlayAnimation` chart event with `force: true` does the same, so never use it with a looping animation. For real speech, give those notes the built-in kind `"k": "noanim"` and play a one-shot animation.

**Note that can only be hit under a condition**: in `onNoteHit`, if the condition isn't met, `event.cancel()`. The note stays alive and can still be hit within its 160 ms window.

**Moving the arrows**: move `strumline.getByIndex(i).x/y` and apply the same offset to every note (`note.x`, `note.yOffset`) and hold note (`holdNote.x`, `holdNote.yOffset`), because `y` is recomputed every frame.

**Screen shader**:

```haxe
var s = new FlxRuntimeShader(Assets.getText(Paths.frag('myeffect')));
s.setFloat('uStrength', 1.0);
PlayState.instance.camGame.filters = [new ShaderFilter(s)];
```

The `.frag` starts with `#pragma header`, reads with `flixel_texture2D(bitmap, openfl_TextureCoordv)` and writes `gl_FragColor`. **ASCII characters only in the whole file, comments included**: one accented letter leaves the camera black. If you sample the texture several times (blur, edges), use `texture2D(bitmap, uv)`, like `adjustColor.frag`: `flixel_texture2D` also applies the blend mode on every read. GLSL 1.00: no mixing integers with floats, loops with a fixed limit.

**Touch**: `TouchUtil.justPressed && TouchUtil.overlaps(sprite, PlayState.instance.camHUD)`.

**Custom death screen**: `GameOverSubState.musicSuffix = '-x'` and `blueBallSuffix = '-x'` in `onSongLoaded` and again in `onGameOver`; they reset on exit. Files: `music/gameplay/gameover/gameOver-x.ogg`, `gameOverEnd-x.ogg`, `sounds/gameplay/gameover/fnf_loss_sfx-x.ogg`.

**Replacing the menu**: a module that detects `Std.isOfType(FlxG.state, MainMenuState)` in `onUpdate` and switches state. Wait ~0.1 s and check `FlxG.state.subState == null`, because Freeplay opens as a substate of the menu. Always leave an option to return to the original menu.

**Swapping the background mid-song**: put every version in the stage JSON with `"alpha": 0`, expose a function in the stage script (`setMode('inside')`) and call it from a custom `SongEvent`. Reset it in `onSongRetry`.

## Useful numbers

- Health: maximum 2, start 1. Sick +0.03, good +0.015, bad 0, miss −0.08.
- Windows: sick 45 ms, good 90, bad 135, shit 160.
- Arrows: 112 px between lanes; the player's strumline starts at `FlxG.width / 2 + 48`, the opponent's at 48. The gap between them is centered at `FlxG.width / 2 - 56`.
- The screen is 1280x720, but on mobile `FlxG.width` can be larger: compute with `FlxG.width`.
- `Conductor.instance`: `songPosition` (ms), `beatLengthMs`, `stepLengthMs`, `currentBeatTime`.

## Lessons on the window, modules and Boyfriend

- **Real window:** don't call `window.move` every frame: it can cause frame drops and ghosting. Use a few sharp jumps on the beat (about 100 per song) and keep smooth motion inside the game.
- **Pause:** substates (pause included) keep calling the modules' `onUpdate`. If you run your own clock, bail out with `if (ps.subState != null) return;`, except in your death screen.
- **Between modules:** `ModuleHandler.getModule('id').myFunction(...)` works; check for `null`.
- **More Boyfriend poses without copying anything:** `characters/BOYFRIEND` ships with the game (0.8.x) and has `boyfriend dodge`, `bf pre attack`, `boyfriend attack`, `BF hit`, `BF idle shaking` and `BF HEY!!`. It works in `FunkinSprite.createSparrow` and as a dialogue speaker's `assetPath`. It is 8192x4096: load it before the song.
- **Custom death:** set `GameOverSubState.blueBallSuffix` and `musicSuffix` before dropping health to 0, hide `GameOverSubState.instance.boyfriend`, add your sprites to the instance and watch `isEnding` for the retry. Clear the suffixes in `onSongRetry`.

## Live cutscenes instead of video

If a base game character has to act in the cutscene, don't paste them on top of an MP4: it shows. Build the scene with sprites inside PlayState.

- A player module with layers (texture, anchor, order, keyframe tracks `[time, value, curve]`) and another module with the data, talking through `ModuleHandler.getModule`.
- In `onCountdownStart`: `event.cancel()`, `ps.isInCutscene = true`, `ps.camHUD.visible = false`, and `ps.startCountdown()` when done. At the end of the song, cancel `onSongEnd` and finish with `ps.endSong(true)`.
- Sprites with `cameras = [ps.camCutscene]`, `scrollFactor` 0 and a high `zIndex`, then `ps.refresh()`. Remove and destroy them all when finished.
- The music is the clock: add up `elapsed` and correct it if it drifts more than 50 ms from `sound.time`.
- Blend the character in: have them pass behind objects (zIndex), cast a shadow on the floor, share the room's light tint, and push or step on things.
- Without a video there is no pause menu in the cutscene: add your own skip key.

## Hiding or fading notes

Notes cross the screen in `720 / (0.45 * scrollSpeed)` ms: about 570 ms at speed 2.8. A larger fixed margin hides nothing. Compute opacity from the on-screen distance to the receptors, not from milliseconds.
