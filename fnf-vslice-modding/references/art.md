# Art: characters, stages and notes

The engine is 2D: "3D" is rendered beforehand and delivered as sprites. Any program works (Blender, Blockbench, hand drawing) as long as you end up with a PNG + Sparrow XML.

## Cube-style 3D character with the bundled tools

```bash
cd scripts/voxel
cp cat_model.py my_model.py             # change boxes, palettes and faces
python3 export_character.py my_model.py --id hero --preview            # quick sheet: look at it
python3 export_character.py my_model.py --id myweek-hero --mod ../../mymod --player
python3 export_character.py other.py --id myweek-rival --mod ../../mymod
python3 export_character.py girl.py --id myweek-friend --mod ../../mymod --gf
```

It writes the atlas, JSON and icon with every animation needed. It takes less than a minute per character. It needs `gcc`, `numpy` and `opencv-python`; `vox.c` compiles itself the first time. `axolotl_example.py` is a full model to read (11 faces, gills, jointed tail, microphone); its singing faces are named by vowel, so add `sing` before running it through the exporter. If the `3dixel` skill is installed, its modeling and texturing rules apply here: `kit.py` and `render.py` use its same box format.

- Bones and pose: `Human(...)` gives hip, torso, head, 3-segment arms and legs that follow the foot. Add bones with `r.bone(name, parent, pivot)` and move them in `extra(t, v, a)`.
- Faces: text grids, one per emotion. They add the most life: `idle`, `blink`, `sing`, `miss`, `dead` at minimum.
- Copy and edit `export_character.py` for custom poses (screams, punches, dances).

## What makes a character work

- **Silhouette**: the four singing poses must be distinguishable in solid black. Exaggerate: up stretches and raises an arm, down squashes and spreads the elbows.
- **Bounce**: the animation overshoots a little on the second frame (1.16) and settles. Six frames at 24 fps are enough.
- **`-hold`** with 4 looping frames for hold notes.
- Dark 5 px outline: it separates the character from the background.
- On-screen size: 380-480 px tall at scale 1.
- The icon is drawn facing right, inside 150x150 with a margin: a head cut by the edge is noticeable.

## Stages

- Layers with increasing `scroll`: sky .15, far .45, middle .8, crowd .92, floor 1, foreground 1.2. That is what gives depth.
- Distant things lighter and less saturated. A quiet floor: the characters stand on it.
- Distant images at half size with `scale` 2: nobody notices and they weigh a quarter.
- A crowd or elements with `danceEvery: 1` make the place pulse.
- Particles in the stage script with `makeSolidColor`: 30 are enough.
- Leave a margin: with `cameraZoom` 0.85 about 1500x850 px are visible, and the camera moves.

## Notes and interface

- Notes ~160 px with `scale` 0.7. Colors: left purple, down blue, up green, right red.
- A special note needs **a different silhouette**, not just another color (ring, spikes, star).
- Receptors: `Static`, `Press`, `Confirm`, `ConfirmHold` per direction, all in **230x230** frames with the drawing centered, `scale` 0.7 and `offsets` [-2, 4]. The game subtracts 28.6 px (`INITIAL_OFFSET`) assuming that margin: with 160 px frames the notes land 27 px to the right of and below the receptor.
- `holdNoteCover` with centered 260x260 frames: `offsets` [10, 27].
- `noteSplash`: the game draws it shifted by 30% of its width. Tune `offsets` by looking at the bench.
- Text in images: check that N and M are distinguishable, and that any accented letters exist in the font.

## Weight

Sheets up to 4096 px, split with `multisparrow` if they don't fit. At the end, `python3 scripts/quantize.py $(find mymod -name '*.png')`.

## Video

1280x720, 24 fps, H.264 `yuv420p` + AAC. A 25 s video takes about 6 MB with `-crf 24`.
