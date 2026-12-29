# Music, vocals and charts

## Files

- `Inst.ogg` and one `Voices-<id>.ogg` track per singer, **all the same length** and with beat 0 at t=0.
- OGG Vorbis 44.1 kHz. Instrumental around −13 LUFS and vocals similar, peaks below −1 dB. Measure with `ffmpeg -i x.ogg -af ebur128=peak=true -f null -`.
- If the audio starts with silence, fix it in the file or with `offsets.instrumental`.
- Constant BPM whenever possible. A tempo change is another `timeChanges` entry.

## Composing with code

`scripts/music/daw.py` is a synthesizer with a mixer (it needs `numpy`, `scipy`, `numba` and `ffmpeg`):

```python
from daw import *
m = Mix(sec=60, bpm=150)
m.track('kick', gain=1); m.track('bass', gain=.9, duck=.45); m.track('voice', rev=.16, dly=.1)
m.tr['kick'].put(0.0, kick()); m.kicks.append(0.0)          # kicks drives the "duck" of other tracks
for step, dur, notes in seq('a3/2 c4/2 e4/4 - (a3 c4 e4)/8')[0]:   # note/duration in sixteenths
    m.tr['voice'].put(step * 60/150/4, sing(notes[0], .2, 'A', **VOICE['bright']))
write('Inst.ogg', master(m.bus(), -13))
```

There are oscillators, drums (`kick snare clap hat ride crash tom`), choir, risers, impacts and `sing()`: a formant voice with the vowels A E I O U. Presets in `VOICE`: bright, warm, deep, dark. Add one per character: `shift` (throat size), `drive`, `rough`, `vib`.

You can't hear it. Measure loudness and spectrum, and tell the person to listen before calling the music done. If they have a DAW, a MIDI file or their own music, use it: LMMS and Ardour are free.

### Avoiding the MIDI sound

Using recordings makes the biggest difference. GitHub has libraries of single samples under free licenses (check each `LICENSE`): `sgossner/VSCO-2-CE` (orchestra), `sfzinstruments/virtuosity_drums`, `sfzinstruments/karoryfer.swagbass`, `karoryfer.growlybass`, `karoryfer.black-and-green-guitars` (CC0), `sfzinstruments/SplendidGrandPiano` (public domain), `sfzinstruments/jlearman.jRhodes3d` (CC BY, credit the author). Clone with `--filter=blob:none --no-checkout` and check out only the folders you use.

- Measure each sample's real pitch before assigning it: names are often an octave off.
- Alternate round robins (`rr1`, `rr2`…), vary volume and timing by a few milliseconds, and play chords with 3-6 ms between notes.
- `scripts/music/sampler.py` does all of this: `Pitched` measures and picks samples, `Hit` mixes the drum microphones, `amp` turns the clean guitar into a distorted one and `limit` masters to a LUFS target.
- Also CC0: `sgossner/VCSL` (congas, güiro, cowbells, claps, harmonicas).
- Mix in layers and compare the level of each section: the chorus must measure louder than the verse.

### Chromatic scale

If the person brings one (`.wav`), split it at the silences, measure each note and check that it rises semitone by semitone. Play each note with its own sample, without stretching it, and drop phrases that go above C6 by an octave: up there the voice loses body. Don't download or include scales made from the game's voices on your own; ask for the file and have the person credit whoever made it.

To make one from the person's own recording, `scripts/music/chromatic.py` tunes a syllable across any range and `Voice.sing()` sings whole phrases: see `meme-mods.md`.

### Melody and chart from the same text

`scripts/music/score.py` sings a melody written as text and gives the chart for the three difficulties:

```python
s = Score(voice, bpm=180, bars=70)
s.sing('opponent', 4, 'a.59/1 den.59/1 tro.64/2! de.62/1 mi.64/1 ca.71/2! sa.69/2 pe.67/2! rro.71>76/4!~ |')   # syllable.note>slide/sixteenths
notes = s.chart('hard')
```

Read `producers.md` first: it explains what makes these melodies work.

## Match the scene

Before composing, look at what happens in the clip or story and say in one line what mood you'll go for: a threat calls for a fast, minor, tense song, not a party one. Changing it later means redoing the instrumental, the melody and the chart. Send a short audio preview before building the rest.

## A structure that works

Intro 4-8 bars · opponent 4 / player 4, repeated · chorus as a duet · bridge with fewer instruments · denser ending. The player **answers** what the opponent sings: the same phrase with a twist. Introduce the new mechanic at an easy moment the first time.

## Charts

- Notes come from the melody: higher contour → right/up, repeated notes in the same lane, one note per syllable. Generate the chart from the same data as the vocals and nothing will drift.
- Build difficulties by removing, not redoing: hard complete, normal without stray sixteenths or doubles, easy in quarters and eighths.
- Avoid: two notes in the same lane less than ~100 ms apart, three lanes at once, and doubles right after a hold note on that hand.
- Suggested `scrollSpeed`: easy 1.6-1.9, normal 2.1-2.6, hard 2.6-3.3.
- Camera: `FocusCamera` two sixteenths before each turn, with `quad` `Out` and duration 6. A small zoom (×1.06) in choruses.
- Measure with `scripts/music/measure.py`. Player's notes per second: easy 1.5-2, normal 2.5-3.5, hard 4-5 (official Hard goes from 2.5 to 4 and Nightmare up to 7). If the person asks for something really hard, aim for 6-7 with a best second of 12-13.
- At sixteenth speed, never two notes in the same lane: turn repeated pitches into trills. Put doubles on accents only, with 160 ms free in that lane.
