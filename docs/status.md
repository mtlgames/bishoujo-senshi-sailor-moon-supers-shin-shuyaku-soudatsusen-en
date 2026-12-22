# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Last build: none (`tools/build.py` comes in phase 3).
- **Done:**
  - Phase 0 (2026-12-23): repo wired, tools fetched, dump hashes recorded, original boots headless to the title menu
    (`tools/routes/boot.txt`), pad input and Lua work.
  - Phase 1 (2026-12-23): recon, all in `docs/re/`. `tools/disc.py` unpacks the disc and reads the game's formats; the facts are
    asserted by `tests/test_disc.py`.
- **What the game turned out to be:** almost no string text. 81 report-card lines (`ENDI.B`, Shift-JIS, BIOS font); 7 movies
  with dialogue drawn into the video; about 24 groups of text drawn as graphics, all uncompressed; and the story talk
  around each fight, which is speech only (about 380 samples in 18 sound banks, not all of them speech).
- **Next (phase 2):** `tools/debug/warp.lua`. Levers, from `docs/re/text.md`: `run_overlay(id)` at 0x800112D4 (a0 = 0-10, hook it and
  change a0), result word 0x8005E400, mode halfword 0x8005CA4C. Scenes to cover: title and each menu, options (4 screens),
  player select, ability points, stage select, talk before and after a fight for each pairing, pause move list for all ten,
  report card for each of the 27 comments, continue, game over, ruins and win movies, credits. Still to find: the
  RAM for both fighters and the story progress, and where the report card is shown (not after a lost first fight).
- **For phase 5, decide early:** the dialogue movies are 2902 frames. Re-encoding them puts about 66 MB of the game's own footage
  in the patch; an engine-drawn scroll does not (`docs/re/movies.md`). The voiced talk needs a subtitle renderer in HIRO and
  ENDI; the `TB2` mouth tables look like ready-made timing.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (needs window focus, not tried). Fighter frames (`CD/*/*.C`) are not
  decoded; no lettering seen on them. Whether the standard edition (SLPS-00262) has the same data track is unknown.
- **Waiting on the user:** nothing that stops work. Agent defaults to confirm or change: D10 (subtitle the voiced talk) and D11 (no
  subtitles for the theme song and fight shouts) in `docs/decisions.md`.
