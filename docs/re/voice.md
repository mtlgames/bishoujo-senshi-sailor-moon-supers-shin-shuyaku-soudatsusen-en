# Speech without text

The story is told by voice: before and after each story fight two portraits talk to each other over a blue background, and
nothing is written on screen. English players need subtitles here (decision D10). **Verified** in the emulator: story mode,
Moon against Chibi Moon, before the fight and after losing it: portraits with moving mouths and name plates, no text.

## Sound banks (`SN/*.M`)

- **T** Each file is one or more `pQES` music sequences, then a Sony VAB: header `pBAV`, sample count at +22, program table,
  tone table (512 bytes per program), 256 sample sizes (x8 bytes), then the ADPCM bodies, which end exactly at the end of the
  file (there is a gap after the header, so count back from the end). All 25 files parse, and every sample starts with its
  zero block. `python -X utf8 tools/disc.py voices SN/091.M OUTDIR` writes them as wavs.
- The file's sequence plays the music; the talk is samples in the same bank, one key each.

| Files | Loaded by | Content |
|---|---|---|
| `02` `03` | HIRO, VS2P, VSCO, TRAN | player select: each character's "pick me" line (31 and 32 samples) |
| `091`-`096` | HIRO | talk before the fight, one bank per playable character, against the other Inner Senshi (133 samples) |
| `101`-`106` | HIRO | the same, against the Outer Senshi (115 samples) |
| `111`-`116` | ENDI | talk after the fight (131 samples) |
| `05` | ENDI | 78 samples, not listened to |
| `04` | TITL, OPTI | 24 samples, not listened to |
| `07` `08` | ENDI | 30 and 33 samples, not listened to |
| `06` | no overlay names it | 31 samples, unused? |

- Which number belongs to which character is a **guess**, except 091 = Moon (she says マーキュリーだけは信じてたのに, and the line about
  Mars). Speech recognition of 02, 091, 101 and 111 gave clear sentences: the draft for phase 4.
- Not every sample is speech: the last one of each bank (key 66) and some short ones are effects or laughs.

## Portraits and lip-sync (`DM/SF/`)

- **T** `.E`, `.V`, `.S` files: slots of 11816 bytes, each an Okumura LZSS stream (ring from 0xFEE, LSB-first flags) of one
  128x160 8bpp TIM. 542 used slots, 243 different pictures. None has text (all looked at).
- Names are speaker pair + kind: `CHJP.V` = Chibi Moon against Jupiter, before the fight; `CHJP.E`, `CHW1`, `CHW2`, `CHLO`,
  `CHDR` = after it (win, lose, draw). **Guess** from the names and the pictures.
- `*.TB2` = tables of (left mouth, right mouth, frames) bytes, 84 bytes a record: the timing of each exchange, so also a
  ready-made source for subtitle timing. **Guess**: the fields fit the pattern, not yet traced in code.

## In the fight

`SD/G*.V` + `.O` are each fighter's shouts and attack names. Not subtitled: they are short calls during play, and the move
names are on the move-list screen in English.
