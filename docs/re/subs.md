# The added English text engine (`patch/subs.c`, `tools/subs.py`)

`tools/subs.py` compiles `patch/subs.c` twice (tools/gcc-mips) and puts a copy, with the text and the font, behind `HIRO.B` and
`ENDI.B`. `build.py` calls it on every build; `<dummy>` padding on the disc shrinks by what the files grow. Everything here is
**verified** in the emulator unless marked.

## Where it sits

| | HIRO | ENDI | How we know |
|---|---|---|---|
| free RAM behind the file | 0x80088744-0x800D9F00 | 0x800718E0-0x8013E500 | `tools/debug/ramfree.lua`: 0x5A fill, 0 bytes changed on the original |
| module starts at | 0x80088800 | 0x80071900 | `MODULES` in `subs.py` |
| subtitle texture (VRAM) | 384,416 | 384,384 | `tools/state.py free`: zero in every state of those screens |
| palette (VRAM) | 384,480 | 384,480 | same |

## Hooks (`MODULES[..]["hooks"]`: the address of a `jal` and what it called before)

| Hook | Replaces | Does |
|---|---|---|
| `voice` | `SsSepPlay` in the overlay's `play()` | looks up bank, group and line; draws the text into a canvas, starts its timer |
| `draw` | `GsDrawOt` | draws the subtitle as two textured sprites after the game's picture |
| `mv_next`, `mv_in`, `mv_strip`, `mv_play` | `StGetNext`, `DecDCTin`, `LoadImage`, the movie player | movie text, below |
| `card_line` | body of ENDI's `draw_line` 0x80067998 | report-card line in our font, 254 px instead of 16 full-width letters |

- A line shows for its voice's length + 0.4 s, at least 1 s and at least 1 s per 18 letters. It goes when the screen's state changes.
- A sound bank is known by its place in the overlay's table (`subs.BANKS`; records of 40 bytes at HIRO 0x8006CE68, ENDI
  0x8006BB34, file name at +36). `tests/test_subs.py` checks it against the files.
- libgs adds the draw buffer's offset to each packet, not to the drawing environment, so `draw()` adds it by itself
  (0x80058CD8 + 2 * the buffer number at 0x8005E390). Without it the text flickers in one buffer of two.
- `.data` comes fresh with the overlay file; `.bss` is never cleared, so nothing may count on it being 0.

## Movies

- The movies on the disc stay untouched, so no footage goes into the patch. The decoder hands over 19 strips of 16 x 224 pixels
  a frame; `mv_strip` changes them in RAM before they go to VRAM.
- Scrolling movies: the first 7 frames show the bare background. They are kept as a plate, and from then on every strip
  is the plate + English text + face icons (`gfx/icons.png`, cut out of the movies by `tools/icons.py`). The scroll follows the
  movie's frame number, at a speed that brings the whole English text through before the movie ends.
- Victory movies: a subtitle from the first to the last frame of the speech (`subs.SPOKEN`).

## Limits, and how to check them

- Boxes: `subs.BOXES` (x, y, pixels, lines); shots of all twelve filled to the limit: `python -X utf8 tools/torture.py` (about a
  minute) -> `work/qa/shots/box_*.png`. The gate `python -X utf8 tools/subs.py check` runs the pixel lint and the skill's
  `boxes.py`; one line by hand: `python -X utf8 tools/subs.py fit talk "Some text"`.
- After a fight each line stands on its speaker's side (`win2`, `lose2`, `draw2` are 2P's): the portraits' mouths alone don't tell who talks.
- Text is printable ASCII. `[n]` = a forced break; the engine wraps by itself, except on the report card (3 stored lines). It takes the
  narrowest width that needs no more lines (`narrow()`, in C and in Python), so no line ends in a lone word.
- `r` is one pixel wider than in the font: "turn" read as "tum".
- Which line plays when: `tools/debug/voicelog.lua`.
- **Not tested:** real hardware. The movies' text costs CPU time in the decoder's callback; in the
  emulator every movie runs to its end, but dropped frames were not counted.
