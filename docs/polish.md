# Polish

Deferred Minor notes. Ticked = fixed, or `waived: reason`. Phase 7 needs every line ticked.

- [x] All 34 English notes of the second story pass (OPHI, MO, CH, VI, JP and fight lines): fixed in `script/*.tsv`.
- [x] Review of the graphics text: `G14_6`, `G14_7`, `G15`, `stf09_p_110` fixed.
- [x] `stf09_p_062`, `stf10_p_118`, `stf11_c_204`, `stf13_p_140`, `stf13_p_156` - readings of these staff names are not confirmed by any
  source - waived: plausible as they are; correct them if one turns up.
- [x] `08_1_02`, `105_0_03`, `094_0_02`, 私 / あたし in Chibi Moon's rows - the transcript may be misheard - waived: the English already follows
  the likely Japanese, and only a listener can settle it (`docs/re/voice.md`).
- [x] Review of phase 6: text rules in `tools/check.py`, spaces of `G17_02`, "before" pictures of `LN.H` / `TK.H`, glossary rows for the
  credits' civilian names and the moves: done.
- [x] G1-G3, smears behind the title logos: fixed, `background()` in `tools/gfx.py` takes sky and pillars from the other five titles,
  planets from their own colours, and the winged horse from `statue()`: one layer built from all six titles inside a drawn outline.
- [x] G1-G3, the part of the horse's head and wing under the old subtitle that no title shows (about 100 x 14 pixels, the English
  subtitle covers most of it) - waived: the art is nowhere on the disc, so it is filled from the horse's own greys and looks soft.
- [x] G24, smears round "Sailor Moon" in the opening movie: fixed in all 48 frames. Moon, Earth and sky are each filled from
  themselves (`MOONS`, `EARTHS`); the old yellow stars, the gold fringe and the ribbon's orange are gone.
- [x] G24, soft spots on the Earth and the moon where the old letters were - waived: the movie shows no frame without the logo there.
- [x] G20, "(facing right)" lost its last rows in six move lists: fixed, drawn last.
- [x] G17 / G18, "u" on the name plates read as "4": fixed, closed bottom row.
- [x] `tools/check.py` in a clone without the dump: fixed, it skips the two steps that read the game's files and says so.
- [x] Status bar name "Chibimoon" - waived: the game's own Latin lettering stays (D15).
- [x] G5 / G6, "VERSTICE" in the title menu (seen in the first build with graphics): fixed, PRACTICE has its own place in VRAM.
- [x] `OPHI_04` "She's right!" / "accept this": fixed as the reviewer suggested.
- [x] `OPHI_10` "they may call it": fixed, "it may be called". The ending stays: "I believe it's not a bad idea" reads stiff.
- [x] `OPHI_15` "And so": fixed as the reviewer suggested, "And with this".
- [x] `OPHI_12` / `OPHI_19` five lines of the opening quarrel start with "Oh," - waived: different speakers, each reads naturally.
- [x] `OPHI_08` このへんで as "here" - waived: "who's really the strongest here" keeps the challenge, and the line is short enough to read as it scrolls.
- [x] Story review after the playtests: `092_0_08`, `08_1_03`, `MC_05`, `card_artemis_3` reworded.
- [x] Same review, `08_0_07` "my future Mama" - waived: one reading wants "back in the future", the next wants this one; it is the original's joke.
- [x] Same review, `08_0_06`, `092_0_09`, `112_0_05`, `112_0_10`, `card_artemis_7`, `card_luna_4`, `07_0_06` - waived: optional taste, each line carries its meaning.
- [x] `116_0_04` "But" alone at a line's end after the new "I" rule: fixed with a comma, "I got burned, but I won".
- [x] Story review of Chibi Moon, `116_0_11`, `106_0_09` - waived: optional register points.
