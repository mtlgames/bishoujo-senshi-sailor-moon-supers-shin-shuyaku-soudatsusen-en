# Movies (`MV/*.STR`)

Standard PS1 STR, MDEC version 3 frames, 15 fps, 9-11 sectors a frame, mono 18.9 kHz XA audio. The extracted files have
2336-byte sectors; `$SKILL/scripts/str2352.py IN.STR OUT.str` makes them readable for ffmpeg. **Verified**: ffmpeg decodes
all 14, and frame counts come from the sector headers. Content: looked at on a frame every 2 s of each movie.

| File | Frames | Size | Content | Text on screen | Speech | English work |
|---|---|---|---|---|---|---|
| `OPHI` | 900 | 304x224 | story intro, Crystal Tokyo | scrolling dialogue with face icons | none (music) | redraw the scroll |
| `MO` | 400 | 304x224 | Moon meets the Outer Senshi, moonlit ruins | scrolling dialogue | none | redraw the scroll |
| `CH` | 360 | 304x224 | the same for Chibi Moon | scrolling dialogue | none | redraw the scroll |
| `VI` | 390 | 304x224 | the same for Venus | scrolling dialogue | none | redraw the scroll |
| `MR` | 308 | 304x224 | the same for Mars | scrolling dialogue | none | redraw the scroll |
| `JP` | 284 | 304x224 | the same for Jupiter | scrolling dialogue | none | redraw the scroll |
| `MC` | 260 | 304x224 | the same for Mercury | scrolling dialogue | none | redraw the scroll |
| `WMO` `WCH` `WVI` `WMR` `WJP` `WMC` | 254-255 | 304x224 | victory: champion picture, a line of speech | "CONGRATULATION!!" (English) | yes | subtitle |
| `SLOP` | 1389 | 304x192 | opening movie, theme song | Japanese logo, about 2 s | song only | English logo |

- The six ruins movies come in the middle of the story, not at the end: in them the Outer Senshi arrive and challenge the
  heroine (their fights then use sound banks 101-106). They play after the report
  card of the 5th win (**verified** by warping, `debug.md`).
- Text: the dialogue of the seven scrolling movies is in `script/movies.tsv`, read from frames 4 s apart (a line stays
  about 8 s on screen, so none can be missed). `[n]` is the line break on screen; the misspelling そのとうり is the game's.
- Speech: checked with speech recognition. `OPHI`, `CH`, `MO` gave nothing but noise (`VI`, `MR`, `JP`, `MC` were not run); each win
  movie has one line, in `script/voice.tsv` (how: `voice.md`); `SLOP` gave the lyrics of the theme song, "Moonlight Densetsu".
- `ENDI.B` names the ruins and win movies, `HIRO.B` the intro, `TITL.B` the opening. The overlays carry the libpress
  decoder and draw 24-bit frames to VRAM (0,0) and (0,240).

## Scrolling dialogue

- The background is one still picture (one for `OPHI`, one shared by the ruins movies) and the first ~2 s show it without
  text, so a clean plate comes from the original. Text and face icons scroll up over it, by eye at constant speed.
  English can be typeset once as a tall strip and laid over the clean plate, frame by frame, with the original scroll
  speed. The face icons can be cut from the original frames.
- Every macroblock with text changes, so these frames must be re-encoded. Budget: at most the original sectors of each
  frame (9-11 x 2016 bytes). All seven together are 2902 frames, about 66 MB of sectors.
- **Patch size risk:** re-encoded movies are the game's footage in the patch (skill: `patchaudit.py` fails it over its
  limit). Alternative that carries no footage: skip the movie and scroll engine-drawn text over a still picture. Decide in
  the phase 5 engine spike.
