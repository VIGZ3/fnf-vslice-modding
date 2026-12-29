# fnf-vslice-modding

A Claude skill that creates, validates and tests Friday Night Funkin' mods for the official V-Slice engine (0.8.x).

## Install

- **Claude (web, desktop or mobile):** download `fnf-vslice-modding.skill` and upload it where you manage your skills.
- **Claude Code:** copy the `fnf-vslice-modding/` folder into `~/.claude/skills/`.

Then ask for something like "make me an FNF mod with an owl DJ and a blackout mechanic".

## What's inside

| Path | Contents |
|---|---|
| `SKILL.md` | Workflow and the most common bugs |
| `references/` | Where to look in the official code, JSON formats, scripts, art, music, other engines |
| `scripts/new_mod.py` | Creates a minimal mod that already works |
| `scripts/validate_mod.py` | Checks JSON, paths, animations and charts |
| `scripts/check_hxc.js` | Compares `.hxc` scripts with the game's real source code |
| `scripts/bench/` | Runs the mod in a web imitation of the engine |
| `scripts/voxel/` | Turns cube-style 3D characters into sprites |
| `scripts/music/` | Synthesizer in Python |
| `evals/` | Test cases for the skill |

## Requirements

Python 3 with numpy, Pillow and opencv-python, plus ffmpeg and Node. Music also uses scipy and numba; the bench uses Playwright and Chrome; characters use gcc.

The bench imitates the game, it doesn't replace it: always try your mod in the real game.

Friday Night Funkin' belongs to The Funkin' Crew. This project is unofficial and includes no game files.
