# How FNF producers work

Read this before composing. It gathers what the people behind the best-known songs say or show, plus measurements of their files. Sources at the end; anything not verified says so. Learn the methods, don't copy melodies, samples or projects.

Contents: [Who and how](#who-and-how) · [What the files show](#what-the-files-show) · [Rules that come out of it](#rules-that-come-out-of-it) · [Why a song sounds like filler](#why-a-song-sounds-like-filler) · [Tools here](#tools-here) · [Sources](#sources)

## Who and how

**Kawai Sprite** (main composer of the game). Started in FL Studio, on Ableton Live since 2019, which he prefers for time-stretching and audio editing. He describes the first batch of songs as a flow session of three to four hours. At first he sang nonsense through an effects chain; now he builds each voice as an instrument and places MIDI notes one by one. Boyfriend's voice goes through Neptune (Reason's pitch corrector), Pico's through a frequency shifter. References: *Vib-Ribbon* for the voices, *PaRappa the Rapper* and *Gitaroo Man* for the spirit, plus hyperpop (100 gecs) and Animal Collective. His goal is everything he loves stitched together like Frankenstein's monster.

**Saruky** (Hotline 024, Deathmatch; musical co-director of the game). Published a list of what they use:
- Console soundfonts first: SGM, Touhou, Chrono Trigger, EarthBound, F-Zero, Kirby, Mega Man X, Mother 3. Chip synths *with glide*, and FM (Dexed, Genny).
- Real band: metal guitars, sampled basses and drums, orchestra, sax.
- Drums: Amen breaks, jungle and hyperpop kits, Hideki Naganuma-style samples (Jet Set Radio).
- Effects: OTT, bitcrushers and old-sampler emulation, console reverbs, tape stop, reversers.
- A whole section of joke sounds: a cat synth, a monk synth, cartoon effects, meme samples. **Humor is an instrument on the list.**

**bbpanzu** (Vs Sky and many joke mods). We found no interview about their method, but they publish their FL Studio projects: see below. Real chromatics, internet and meme samples, rock guitars over chiptune, and a tutorial on making chromatics.

## What the files show

52 FL Studio projects and the charts of bbpanzu, and 50+ official charts, measured with `measure.py`:

| | bbpanzu's vocal melodies |
|---|---|
| Tempo | median 175 bpm; more than half between 170 and 225 |
| Range | 24 semitones, two full octaves |
| Motion | 19% repeated notes, about 45% steps, 9% leaps of a fifth or more |
| Rhythms | 12 different distances between notes per song |
| Sixteenths | 24% on average, 40-60% in the intense songs |
| Slides | none in old projects, 12-24% of the notes in the recent ones |
| Most used | soundfont player (33 of 52), Slicex to chop breaks (27), 3x Osc (25), Vocodex (16), Newtone (12) |

| Player's side | notes/s | best second | sixteenths | doubles |
|---|---|---|---|---|
| Official Hard | 2.5-4 | 6-11 | 7-40% | 0% |
| Erect / Nightmare | 3.5-7.3 | 8-15 | 30-90% | 0-7% |
| Pico mixes | 3-5 | 7-12 | 10-70% | 8-15% |

## Rules that come out of it

1. **The voice is a lead instrument, not a singer.** Give it runs, trills, two-octave jumps and slides that nobody could sing.
2. **Break the grid.** Even eighth notes are the number one sign of a flat melody. Mix 3-3-2 groupings, sixteenth pickups, triplets, rests on the beat and one long note after a run.
3. **A hook of 3-5 notes with its own rhythm**, repeated and twisted. If you can't tap it with your fingers, it isn't one.
4. **The answer imitates and one-ups**: same rhythm, different ending, higher or faster each time.
5. **Dynamics in every note**: accents, soft ghosts, staccatos, voices that break at the top, glides from the previous note, vibrato only on long ones.
6. **The consonant goes before the beat, the vowel on it.** Otherwise fast voices sound late.
7. **They interrupt each other.** Ad-libs in the other's gaps, a raw phrase as a drum hit, stutters before a drop.
8. **Double the melody** quietly with a chip lead in choruses: it stays clear even if the voice screams.
9. **The bass moves**: octaves, fifths and chromatic approaches, not only the root.
10. **Chopped breaks over programmed drums**, with rolls and pitch changes at the end of each phrase.
11. **Change the scene every 8 bars**: what enters, what leaves, a tape stop, a silence, a key change for the last chorus.
12. **One absurd turn.** A cheerful detour in the middle of a chase, played completely straight, is funnier than a joke sound every two bars. Tie it to the picture.

## Why a song sounds like filler

Checklist from a version that was rejected as "simple, like a content farm video":
- 4% sixteenths and 3 notes per second: everything on the eighth-note grid. Fixed: 79% and 7 on Hard, with triplets and doubles.
- Every note at the same volume, with no slides and no reaction to the other voice.
- A groove that loops from start to end without a surprise.
- Good samples: **they don't fix a flat melody**. Write and measure the melody before polishing the sound.

## Tools here

```bash
python3 scripts/music/measure.py mymod/data/songs/x/x-chart.json    # compare with the official numbers
python3 scripts/music/measure.py somebody.flp                       # look inside a project: tempo, plugins, slides
```

`score.py` writes the melody as text (`rro.71>76/4!~` is a slide with accent and vibrato) and returns the vocal track and the chart. `chromatic.py` has `to`, `prev`, `formant` and `drive`. `sampler.py` has `chop`, `crush` and `tape_stop`.

The classic Amen break and game soundfonts are not free samples. Play your own break with CC0 drums, crush it to 12 bits and chop it: it works the same.

## Sources

- Kawai Sprite: [interview about the game's influence](https://www.yahoo.com/entertainment/articles/friday-night-funkin-became-most-130000458.html) and [Funkipedia](https://fridaynightfunkin.wiki.gg/wiki/Kawai_Sprite)
- Saruky: [their own list of tools](https://docs.google.com/document/d/1wva21t4HHb8nIK71KqAXQxHTl9IXU-dEH8g249SdHWo/edit). Dubstep and Undertale are often named as influences, but we couldn't confirm it with a primary source
- bbpanzu: [public projects and charts](https://github.com/bbpanzu/bb-fnf-mods)
- More guides, videos included: [awesome-funkin-resources](https://github.com/FunkinCrew/awesome-funkin-resources), such as LongestSoloEver's on duets and common mistakes (not watched for this guide)
