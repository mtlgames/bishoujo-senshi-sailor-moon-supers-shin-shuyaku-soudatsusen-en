# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. Last build: none (`tools/build.py` comes in this phase).
- **Done:**
  - Phase 0 (2026-12-23): repo wired, tools fetched, dump hashes recorded, original boots headless to the title menu
    (`tools/routes/boot.txt`), pad input and Lua work.
  - Phase 1 (2026-12-23): recon, all in `docs/re/`. `tools/disc.py` unpacks the disc and reads the game's formats; the facts are
    asserted by `tests/test_disc.py`.
  - Phase 2 (2026-12-23): debug warp. `python -X utf8 tools/scenes.py` reaches 217 scenes from a cold boot (state + shot in
    `work/states/`): six titles, options, select screens of every mode, stage select, ten move lists, announcer calls and
    winner names, talk before and after a fight for each pairing, all 27 report-card comments, continue, game over, ruins
    and victory movies, credits. Map: `docs/re/debug.md`. `tools/mips.py` lists code with resolved addresses.
- **What the game turned out to be:** almost no string text. 81 report-card lines (`ENDI.B`, Shift-JIS, BIOS font); 7 movies
  with dialogue drawn into the video; about 24 groups of text drawn as graphics, all uncompressed; and the story talk
  around each fight, which is speech only (about 380 samples in 18 sound banks, not all of them speech).
- **Found in phase 2:** the title takes the name of the last story winner, so there are **six different logos** to redraw, not one
  (`graphics.md` G3). The move list shows on pause in practice mode only. The report card comes after every won story fight.
- **Next (phase 3):** `tools/build.py`: rebuild the disc from `work/disc/files` + `disc.xml` with mkpsxiso, byte-identical to Track 01, as a
  test; it must call `tools/check_rom.py` first and write `build/sailormoon_en.cue`. Only Track 01 changes in this project, so
  the .cue can point at the original audio tracks. `tools/scenes.py` uses the build as soon as it exists (`--original` for the disc).
- **For phase 5, decide early:** the dialogue movies are 2902 frames. Re-encoding them puts about 66 MB of the game's own footage
  in the patch; an engine-drawn scroll does not (`docs/re/movies.md`). The voiced talk needs a subtitle renderer in HIRO and
  ENDI; the `TB2` mouth tables look like ready-made timing. For the full length of a talk, warp with `--var STAY=1`.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (needs window focus, not tried). Fighter frames (`CD/*/*.C`) are not
  decoded; no lettering seen on them. Whether the standard edition (SLPS-00262) has the same data track is unknown.
- **Waiting on the user:** nothing that stops work. Agent defaults to confirm or change: D10 (subtitle the voiced talk) and D11 (no
  subtitles for the theme song and fight shouts) in `docs/decisions.md`.
