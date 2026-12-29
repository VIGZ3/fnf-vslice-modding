# Meme mods: from a clip to a song

A real person (or pet, or object) cut out of a viral video sings with their own voice, over the place where it was filmed. What makes it work is that everything comes from the clip: real gestures, real syllables, the real place.

Contents: [Order](#order) · [Listen](#1-listen-to-the-clip) · [Who sings](#2-who-sings) · [Cutouts](#3-cutouts) · [Stage](#4-stage-and-cutscene) · [Chromatics](#5-chromatics-and-lyrics) · [Requirements](#requirements) · [People](#people-in-the-clip)

## Order

1. Transcribe with times, look at every speaking part, and list who says what.
2. Say in one line the mood and genre you'll go for, and send a song preview early: it is what people most often want changed.
3. Cutouts, background, chromatics, song, chart, cutscene. Then `validate_mod.py`, `check_hxc.js`, the bench, and a gameplay video with `record.py`.

## 1. Listen to the clip

```bash
python3 scripts/clip/transcribe.py clip.mp4 10.4 12.5 --lang es      # word by word, with times
```

Whisper alone doesn't separate voices. Look at frame sheets (`ffmpeg -vf fps=4,scale=480:-2,tile=8x7`): whoever speaks with a closed mouth on screen is somebody behind the camera. Ask the person if it isn't clear. Find syllable limits in a spectrogram zoomed to 1-2 seconds, with a mark every 50 ms.

## 2. Who sings

- The person on screen is the opponent. If someone is filming, they are a great player in **first person**: their hands in the foreground, `zIndex` above the opponent, cut by the bottom of the screen.
- No girlfriend: `"girlfriend": ""`. The game accepts it and starts the camera on the opponent.
- Icons: the same face in three moments (normal, scared, shouting) with a white outline.

## 3. Cutouts

```bash
python3 scripts/clip/cutout.py clip.mp4 cut --frames 402:426:3 313:321:2 --crop 1080:598:0:661
```

- Pick frames by gesture: a still stretch for `idle` (8 frames at 12 fps), and four different screams for the directions. Crouching works for down, a wide open mouth for up, looking aside and spread arms for the sides. Exaggerate with ±7° of tilt and 40-60 px of shift.
- Real video plus a squash and stretch of 3-5% on the first two frames gives the FNF bounce. Add `-hold` by looping the last four frames.
- Normalize the size: the person moves closer to and farther from the camera. Anchor by the **center of the head** and the bottom edge.
- If the video cuts the legs, that cut must stay below the screen: put the sprite's base 10-20 px under the edge, lower the tilted poses a bit more and don't let the camera go down. Zoom in, never out.
- The models fail with hands and objects near the lens. Draw the outline by hand on an enlarged frame with a grid, smooth it with a spline and fill the edge with the inner color.
- Repeat frames by name in the XML without repeating pixels: one `SubTexture` more, same rectangle.

## 4. Stage and cutscene

```bash
python3 scripts/clip/clean_plate.py clip.mp4 plate.png --at 12.37 --near 1 1 --crop 1080:598:0:661
```

Rebuild the background **from the cutscene's last frame**, and place the opponent where they are in that frame. The video ends, the arrows appear, and the cut is invisible. The code to enter the song without a countdown is in `scripts.md`. On retry, don't repeat the video.

Extra reference images (a second meme, a photo) work as a surprise: a full background that changes on the drop, or a prop that falls into the stage and dances with `danceEvery: 1`.

## 5. Chromatics and lyrics

```bash
python3 scripts/music/chromatic.py clip.mp4 rro.wav --syllable 11.95 12.08 12.24 12.32 --scream
```

```python
from chromatic import Voice
v = Voice('clip.mp4', quiet=[(12.6, 13.1)])                 # quiet: gaps with no voice, to clean the noise
v.syllable('ca', 11.388, 11.44, 11.55, 11.575, scream=True); v.syllable('sa', 11.60, 11.665, 11.74, 11.77, scream=True)
track[i:i+n] += v.sing('ca', 71, .16)
```

- Don't use a single sound: cut 15-20 syllables per person and make them **sing the clip's phrases**. It is much funnier than a plain chromatic, and one syllable per note gives you the chart for free.
- Keep each voice near its natural pitch: about ±5 semitones for speech, more for screams. Check afterwards with `transcribe.py`: if it understands the sung phrase, so will people.
- Hoarse screams fool pitch detectors, which lock onto a harmonic. Use `chromatic.error()`, which looks near the expected note.
- Sing the main phrase slowly the first time it appears, so people recognize it. After that, chop it, speed it up and slide it all you want.
- Leave the clip's best line raw: a bar of silence, the untouched phrase ending right on the downbeat, and the drop.
- Raw phrases on the bridge don't fall on the grid. Put each note at the real time of its syllable.
- Also deliver the chromatics as WAV: the person can use them in their DAW.

## Requirements

`onnxruntime`, `opencv-python`, `numpy`, `scipy`, `numba` and `ffmpeg`, plus access to huggingface.co the first time (about 1.2 GB with transcription, 200 MB with cutouts only). No torch. If pip has no network, git from GitHub and Hugging Face often still work.

## People in the clip

They are real. Use the gestures and words they actually had: don't alter their face or body, don't put words in their mouth, and don't make them the target of humiliation. If the clip looks private or shows a minor, ask before going on. Credit the original authors in the README, and never upload the clip, the voices or the cutouts to the skill's repository.
