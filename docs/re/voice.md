# Speech without text

The story is told by voice: before and after each story fight two portraits talk to each other over a blue background, and
nothing is written on screen. English players need subtitles here (decision D10). **Verified** in the emulator: story mode,
Moon against Chibi Moon, before the fight and after losing it: portraits with moving mouths and name plates, no text.

Facts marked **T** are asserted in `tests/test_disc.py` or `tests/test_script.py`.

## Sound banks (`SN/*.M`)

- **T** Each file is one or more SEP groups (`pQES`), then a Sony VAB: header `pBAV`, sample count at +22, program table,
  tone table (512 bytes per program), 256 sample sizes (x8 bytes), then the ADPCM bodies, which end exactly at the end of the
  file (there is a gap after the header, so count back from the end). All 25 files parse, and every sample starts with its
  zero block.
- **T One sequence = one spoken line.** A sequence is a program change and one to five notes; each note plays one sample, and
  the note's time is where that part of the line starts. Every sample but the effect belongs to at least one line.
  The effect is the last sample of each bank (`06` has none); a sequence that plays only that one is a menu jingle, or an
  empty slot (a character against herself). `disc.lines(d)` reads them, `disc.spoken(d)` leaves the jingles out.
- Line id: `<bank>_<SEP group>_<sequence>`, e.g. `091_0_04`. `python -X utf8 tools/disc.py voices SN/091.M OUTDIR` writes each
  line as a wav, timed as the game plays it. The text is in `script/voice.tsv`, one row a line.
- Fighter ids as in `debug.md` (0 Moon, 1 Mercury, 2 Mars, 3 Jupiter, 4 Venus, 5 Chibi Moon, 6 Pluto, 7 Neptune, 8 Uranus, 9 Saturn).

| Files | Loaded by | Lines | `box` in `voice.tsv` |
|---|---|---|---|
| `091`-`096` | HIRO | talk before the fight for hero 0-5: sequence `2 + 2 * opponent` is the hero, the next one the opponent's answer | talk |
| `101`-`106` | HIRO | the same against the Outer Senshi: `2 + 2 * (opponent - 6)` and the one after it | talk |
| `111`-`116` | ENDI | what hero 0-5 says after beating opponent `sequence - 2` | talk |
| `07` `08` | ENDI | won / lost, two versions (groups 0, 1), fighter = sequence - 2 | result |
| `05` | ENDI | groups 0-5: countdown 10 to 0 for heroes 0-5, then "play again" (sequence 13); group 6: three lines of Tuxedo Mask | count, continue |
| `02` | HIRO, VS2P, VSCO, TRAN | "pick me", two versions, fighter = sequence - 2 | menu |
| `03` | HIRO, VS2P, VSCO | group 0: ability points, by fighter; group 1: VS calls (2-4), names (5-14) | menu |
| `04` | TITL, OPTI | 2 options, 3-8 title calls, 9-14 "choose a mode", by hero | menu |
| `06` | no overlay names it | the ten transformation calls | unused |

- **Verified** for HIRO in code: 0x800628B4, 0x80062904 play `opponent * 2` (`(opponent - 6) * 2` for the Outer Senshi) through
  `play(group, line)` 0x800666EC, 0x80062D24 and 0x80062D7C the same + 1. The ENDI mapping, and who says the lines of `02`-`05`,
  `07`, `08`, come from the text (names, 僕 for Uranus and so on): **guess** where a line names nobody.

## The transcripts (`script/voice.tsv`)

Two speech-recognition models (Whisper large-v3 and large-v3-turbo) on each line; where they disagreed or made no sense the
text was corrected from context. Nobody has listened to them. Weak spots, most of them harmless to the meaning: `101_0_08` (heard as 足焼きや, written お仕置きよ), `094_0_11` (伊達に), `111_0_10` (守ったわ), `116_0_05` (heard as 重力合成す, written
柔よく剛を制す: the one real guess, but it fits Chibi Moon beating Jupiter), `03_1_03` (タイ or はい), `08_1_02`.

The six win movies (`W??.STR`) share one music track: the median of the six soundtracks is the music, and taking it away leaves
the speech, from about 3 s to 11 s. In `WMO` the end was heard as 主役はおしぼうされぬ and is written 押しも押されもせぬ.

## Portraits and lip-sync (`DM/SF/`)

- **T** `.E`, `.V`, `.S` files: slots of 11816 bytes, each an Okumura LZSS stream (ring from 0xFEE, LSB-first flags) of one
  128x160 8bpp TIM. 542 used slots, 243 different pictures. None has text (all looked at).
- Names are speaker pair + kind: `CHJP.V` = Chibi Moon against Jupiter, before the fight; `CHJP.E`, `CHW1`, `CHW2`, `CHLO`,
  `CHDR` = after it (win, lose, draw). **Guess** from the names and the pictures. A `.V` file holds the hero's pictures in slots
  0-3 and the opponent's in 4-7 (HIRO 0x80061F90 reads them so).
- `??.TB2`: the mouth timing, 10 opponents x 3 records x 84 bytes. Record = first picture, then pairs (frames to wait, next
  picture); picture 0xFF ends it. Opponents are in the order of the file-name table at 0x8006D61C: Saturn, Pluto, Jupiter, Mars, Moon,
  Chibi Moon, Mercury, Venus, Uranus, Neptune. **Verified** by length on all 162 lines: record 0 is the hero's line,
  record 1 the answer, record 2 the line after a win, each -14 to +62 frames (mostly +20 to +45) from the line's length at 60 a second.
  So a subtitle can be shown for exactly as long as its record runs. `ED.TB2` and `SL.TB2` have the same format, not mapped.

## In the fight

`SD/G*.V` + `.O` are each fighter's shouts and attack names. Not subtitled: they are short calls during play, and the move
names are on the move-list screen in English.
