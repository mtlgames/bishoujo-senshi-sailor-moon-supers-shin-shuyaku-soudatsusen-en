# Text and program flow

Addresses are RAM addresses; "file" means the offset in the named disc file. Get the files with
`python -X utf8 tools/disc.py extract` (-> `work/disc/files/`). Facts marked **T** are asserted in `tests/test_disc.py`.

## Where the text is

There is almost no string text. Everything the player reads is one of these:

| What | Where | Notes |
|---|---|---|
| Report-card comments (81 lines) | `ENDI.B`, Shift-JIS | the only text strings in the game (below) |
| Story intro and six endings | drawn into the video of `MV/OPHI.STR`, `MV/{MO,MC,MR,JP,VI,CH}.STR` | `movies.md` |
| Menus, names, move lists, HUD, credits | TIM and raw images | `graphics.md` |
| Fight intro and win/lose talk, win movies | speech only, nothing on screen | `voice.md` |

**Verified** by a scan of every file except movies and CD audio for NUL-terminated Shift-JIS on 4-byte alignment: only
`ENDI.B` has readable strings; the other hits are pixel or sound bytes (each checked by content for the `.B` files and
the EXE; for `CD/`, `SN/`, `SD/`, `BG/` by a sample). A first scan that wanted half of each string to be kana found
nothing, because the game pads each line with full-width spaces.

## Report-card strings (`ENDI.B`)

- **T** Pointer table at file 0xAD00 (0x8006BD00): 81 words = 3 speakers x 9 comments x 3 lines. Speaker 0 is Tuxedo Mask,
  1 Luna, 2 Artemis (**verified**: 0x80059F3C picks the speaker, `debug.md`; `ED.M` has one bubble picture for each).
- **T** Text at file 0x29C-0xDFF, 36 bytes a line: 16 full-width characters padded with 0x8140, a NUL, 3 bytes of
  alignment. No control codes. All 81 pointers differ. In the file the lines run backwards; use the table's order.
- File 0xE00 holds the full-width digits `９８７...` with their own pointer at 0xAE44, right after the table. No code names that
  pointer and no screen showed them, so they are not in the script.
- **T** `script/card.tsv` has the 27 comments, a row each (`[n]` between the lines, padding left out); `script.encode_card()` puts
  them back byte for byte, and every byte of the text range comes from a row. No other Shift-JIS run is in a `.B` file or the EXE.
- The code picks a comment from the fight's statistics (0x80067C.. on, second copy at 0x800682..: both read
  the same table through `lui`/`addiu` pairs, line k at 0x8006BD00 + 4k, stride 0x6C a speaker).
- **Draw routine 0x80067998(string, x, y)** (**verified** by disassembly): per 2-byte character, `Krom2RawAdd`
  (0x8003C26C, BIOS B0:51) gives a 16x15 1bpp glyph, expanded to 16bpp white (0xFFFF) or transparent (0) and sent to VRAM
  at x + 16 * n. Lines go to VRAM (0x300,0xF0), (0x200,0x1F0), (0x300,0x1F0). It is the only caller of `Krom2RawAdd`
  in `ENDI.B`; the EXE has none.
- English plan (phase 5): replace the glyph fetch so each 16-pixel cell takes two 8-pixel letters: 32 letters a line, and
  the text still fits its 36-byte slot. A proportional font in the same strip fits more.

## Program flow

- EXE `SLPS_002.60`: loads at 0x80010000 (0x45800 bytes), entry 0x80020BC0, main loop 0x80010F64.
- **T** Overlays: every root `.B` file loads at 0x80061000. Table at 0x8003C58C: 11 pairs {file name, entry point}:
  0 GAME, 1 TITLE, 2 SOUND, 3 LOAD, 4 TITL, 5 HIRO, 6 VS2P, 7 VSCO, 8 TRAN, 9 OPTI, 10 ENDI.
- **`run_overlay(id)` = 0x800112D4**: loads the file and calls its entry point. Prints its progress through BIOS printf.
- Main loop (**verified** by disassembly): run TITL. Word 0x8005E400 = result (2 = the attract demo: LOAD, GAME, back to
  TITL). Else halfword 0x8005CA4C = mode: 0 story, 1 versus, 2 practice, other: options.
  Story: HIRO (intro movie, player select, ability points, talk) -> LOAD -> GAME (the fight) -> ENDI (talk, continue, game
  over, report card, ruins and win movies, credits), with 0x8005E400 deciding what follows: 0 back to the title, 2 fight
  again, else on to HIRO.
- Seen in the emulator after a lost story fight: WINNER call, voiced talk, CONTINUE ?, GAME OVER, opening movie. The report
  card comes after every won story fight instead (**verified** by warping, `debug.md`).
- `SOUND.B` is a leftover sound test ("Demo Init Start!!"). It wants `\DB\SOUND1.TIM`, `SOUND2.TIM` and `SNDASC.TIM`,
  which are not on the disc, and no call with id 2 was seen in the main loop.
- There is no memory-card code or save text in any file, so there are no saves to keep compatible.

## Space

- No free space was needed or proven. The report-card lines fit in place at 32 half-width letters.
- `ENDI.B` ends at 0x800718E0 while `GAME.B`, loaded at the same address, ends at 0x800989E4, so RAM after `ENDI.B` may be
  free when it runs. **Guess**: its BSS and load buffers are not mapped. Trap-fill it before use.
- Disc: `MV/GOMI.Z` (33.8 MB, "trash") is padding at the end of the data track; no overlay names it.

## Prior work

No English patch of this game was found (web search, 2026-12-23: psxdatacenter, Wikipedia, general search). The English
patches that exist are for the Super Famicom game *Zenin Sanka!! Shuyaku Soudatsusen*, whose move names are the same
canon attacks. Standard edition: SLPS-00262, same date, 21 tracks. Whether its data track matches this one is unknown;
the disc's volume id says `SLPS_00260`.
