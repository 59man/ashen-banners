---
name: game-music
description: Use when making, replacing or judging music for this game (menu, campaign, battle, victory and defeat tracks, a new faction's playlists), and before calling a track good or ready to hear. Not for sound effects or voices (docs/tools.md).
---

# Making and judging the game's music

Claude cannot hear. A spectrogram shows noise and gaps, not style: in December 2026 a whole playlist passed that check and sounded like
electronic music. So every track is measured, and the owner's ears decide.

## Order of work

1. **Write the order** (the caption) by the rules below.
2. **Make it:** `OUT=build/music tools/make_music.sh <key> <seconds> "<caption>" [--loop]`. It makes four takes (`TAKES=8` for more), scores
   them and keeps the best. Playlist tracks are 150 s, end scenes 60 s.
3. **Judge it:** keep a track at `fits` 0.70 or more and `worst` 0.30 or more, `gaps=0`, and above the track it replaces. Else change the
   wording, not only the dice. Always look at a spectrogram: noise, but also a drone. On 2026-12-26 two takes scored 0.85 and 0.86 and were one held chord (flat, unbroken
   stripes from start to end); a real piece shows notes that change.
4. **Put it in** `assets/sounds/music/` (`screens`, `campaign` or `battle`), change its line in `SOURCES.txt` (caption, date, score, "not yet heard by the owner"), run `--import`.
5. **Tell the owner** which tracks are new, with one command to hear them. Say plainly that nobody has listened yet.

## Writing the order

Tried on 2026-12-25 with 24 takes of 30 s for the same battle (`fits`, mean of the takes):

| Order | fits |
|---|---|
| a list of words with commas ("relentless undead army battle music, heavy marching drums, ...") | 0.00 |
| whole sentences that name the players and what each one plays | 0.46 to 0.62 |
| the same with sections in the lyrics field, tempo and key | 0.12 |
| the same with `use_cot_caption` off (the planner may not reword it) | 0.13 |

- First sentence: what it is and who plays it, "Orchestral film score for ..., played by a live symphony orchestra."
- Then what each group plays: low strings, brass, violins, choir. Three or four groups, each with a verb.
- Drums last and only as accents: "concert timpani strike the accents". Words such as pounding drums, beat, relentless or driving rhythm
  bring a modern drum kit. "Hand drums", "rattles" and "pulse" too: 0.02 to 0.19, heard as hip hop (2026-12-28); "large frame drums strike a few slow accents" gave 0.87.
- Close with "Acoustic instruments only, recorded in a large hall." No names of real composers, works or games.
- Lyrics stay `[Instrumental]`; no tempo or key.

Tried on 2026-12-27, four takes of 150 s each: an order that opens with a choir, tribal drummers or "old medieval instruments" scored 0.10 to 0.55 (heard as jazz or hip hop). The same instruments
inside the sentence "Orchestral film score for ..., played by a live symphony orchestra with ..." scored 0.45 to 0.95. So: the orchestra is the frame, the faction's own instruments carry the melody or the pulse in it.
`LYRICS="..."` in front of `make_music.sh` has a choir sing words of our own (the Cult's chant).

`tools/measure_music.py` finds what the listening model does not hear: `top` is the loudest single high tone (what the owner calls great has 0.14 or less, what hurt his ears 0.36 to 0.63), `start` the first 20 s
against the whole, `clip` full-scale samples. `make_music.sh` takes points off for all three, cuts a quiet start and evens the loudness.

## Listening tools

| Tool | Good for | Not for |
|---|---|---|
| `tools/listen_music.py <files>` | does it fit the setting, the same number each time (checked on 80 labelled recordings) | the exact style's name; drums alone and choirs were not tested |
| `tools/listen_music.py <files> --ask "..." --ask "..."` | which of two or more descriptions is nearer | yes or no about one thing |
| `ace-understand` (`docs/tools.md`) | a description in words | proof: it called one track a rock band and, from another part of it, a sad orchestra |
| MCP server `audio-analyzer` | loudness, tempo, key, sections | style |

## The owner's corrections: ask each one

Each one becomes a line here at once, in the commit that queues his note.

- No sound of an electric flute or any other instrument that was not ordered (note 144).
- Listen to the start by itself: the first 30 to 40 s must be as good as the rest (notes 146, 147). Score the opening apart with `tools/listen_music.py`.
- Nothing shrill or harsh: no high, furious violins over loud brass; measure loudness, clipping and the share of high tones (note 148). A good score said nothing about it: that track had 0.87.
- He likes pipe organs (note 143), and for the Crown a slow march with a men's choir and a broad melody (note 149).
- Each faction has its own instruments and manner; two factions must not sound alike (note 156): the Beasts tribal drums, the Crown choir and slow march, the Dead pipe organs, the Humans medieval with soft flutes and lyres beside
  the orchestra, the Cult chanting that praises creatures of the deep, the Throne mysterious, a people of snakes. Not one symphony orchestra for all.
- The music is there from the first second and stays even: no start that is almost silent (note 154), no lone loud flute at the start (note 153).
- No stop in the middle of a battle track: a hole of half a second or more, other music after it, or a sudden jump in loudness (note 194). `tools/mend_music.py --stops <files>` finds them, without `--stops` it joins the music.
- No background that sounds like car horns: blaring, out-of-tune brass (note 196). No broken end.
- No part much louder than the rest, no high whistling tone, also when the measured share of high tones is small (note 196: four tracks passed the check of 2026-12-27). What hurt him: single held notes at 900 to 1800 Hz, 5 to 15 dB over the middle loudness; `tools/mend_music.py --soft` turns them down, `make_music.sh` runs it.
- No single note held for ten seconds or more at the start (note 197).
- What he calls great, as a measure for new ones: `campaign_music_2`, `campaign_music_3`, `campaign_music_throne`, `campaign_music_dead_2`.
