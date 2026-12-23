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
- [ ] G1-G3, smears behind the title logos (`title()` in `tools/gfx.py`): right of "Mars", above "Venus" and "Sailor" (`TVI`, `TMR`), round
  the planet in `TMC`. Take sky and pillar pixels from the other five titles where their logo leaves the spot free; blur only the rest.
- [ ] G24, orange and grey blobs of the old letters beside "Sailor Moon" in the gold part of the opening movie (frames 0x17f, 0x182;
  under two seconds). Grow the hidden area for those frames if that is cheap.
