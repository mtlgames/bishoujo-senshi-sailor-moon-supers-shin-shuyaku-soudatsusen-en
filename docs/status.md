# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. Last build: 2026-12-23 in phase 5, marker text in all 311 rows; the English text and
  the redrawn graphics have not been built or seen in the emulator yet.
- **Done:**
  - Phase 0 (2026-12-23): repo wired, tools fetched, dump hashes recorded, original boots headless to the title menu
    (`tools/routes/boot.txt`), pad input and Lua work.
  - Phase 1 (2026-12-23): recon, all in `docs/re/`. `tools/disc.py` unpacks the disc and reads the game's formats; the facts are
    asserted by `tests/test_disc.py`.
  - Phase 2 (2026-12-23): debug warp. `python -X utf8 tools/scenes.py` reaches 217 scenes from a cold boot (state + shot in
    `work/states/`): six titles, options, select screens of every mode, stage select, ten move lists, announcer calls and
    winner names, talk before and after a fight for each pairing, all 27 report-card comments, continue, game over, ruins
    and victory movies, credits. Map: `docs/re/debug.md`. `tools/mips.py` lists code with resolved addresses.
  - Phase 3 (2026-12-23): `tools/build.py` packs `work/disc/files` + `disc.xml` with mkpsxiso (2 s) into a Track 01 with the
    original SHA-1 (`tests/test_build.py`). The last sector is copied from the original: it is empty but holds 24 stray ECC
    bytes mkpsxiso can't make. The build stops if the CD audio would move, so files must not push the data track's size
    (1201 padding sectors sit at its end, `<dummy>` in `disc.xml`; `build.py` shrinks that by what a file grows).
  - Phase 4 (2026-12-23): all Japanese is in `script/*.tsv` (`tests/test_script.py`): `card.tsv` 27 report-card comments, read
    from `ENDI.B` and re-encoded byte for byte; `movies.tsv` 67 speeches drawn into the 7 dialogue movies, read off the frames;
    `voice.tsv` 349 spoken lines with speaker and opponent, from speech recognition (weak spots: `docs/re/voice.md`). Text
    drawn as graphics stays listed in `docs/re/graphics.md`.
  - Phase 5 (2026-12-23): English text engine (`patch/subs.c`, `tools/subs.py`, `docs/re/subs.md`): voice subtitles, the scrolling
    movies redrawn at run time, victory-movie subtitles, report card in a proportional font. Nine boxes measured
    (`docs/boxes.tsv`, shots by `tools/torture.py`); `tools/subs.py check` is the width gate, `tests/test_subs.py` the engine's tests.
  - Phase 6 (2026-12-23): all 311 subtitled rows of `card.tsv`, `movies.tsv`, `voice.tsv` are English (132 rows of `voice.tsv` are
    not subtitled, D12), reviewed twice (batches and the 8 story chapters, no Critical / Important open); `glossary.md`, `docs/style-reference.md`, `docs/synopsis.md` written. All graphics
    rows G1-G24 are redrawn by `tools/gfx.py` from `script/graphics.tsv`, the opening movie's logo through `tools/mdec.py`
    (`docs/re/graphics.md` "The redraws", `tests/test_gfx.py`). Reviews run with `tools/review.py`. After the harness's review: old
    ink and clipped frames fixed (G8, G14, G16, G20) and tested; `batches.py lint` also wants every graphics row and a story verdict
    for each chapter as the script reads now, so a changed line needs its chapter reviewed again.
- **What the game turned out to be:** almost no string text. 81 report-card lines; 7 movies with dialogue drawn into the video;
  about 24 groups of text drawn as graphics, all uncompressed; and the story talk around each fight, which is speech only (162
  lines, plus 55 won / lost, continue and win-movie lines).
- **Found in phase 2:** the title takes the name of the last story winner, so there are **six different logos** to redraw, not one
  (`graphics.md` G3). The move list shows on pause in practice mode only. The report card comes after every won story fight.
- **Next (phase 7):** put the redraws into the build: `gfx.files()` gives `{path on the disc: bytes}`, all the size of the original, but
  `build.py`'s `edited()` knows only root files (`HIRO.B`, `ENDI.B`), not paths such as `DM/OP.M`. For `MV/SLOP.STR` check that
  mkpsxiso makes new EDC / ECC for the changed sectors (`tools/mdec.py` leaves the old ones). Then build, boot, and look at each
  graphics screen (`tools/scenes.py`) and at the opening movie. Set the phase's check in `status.json` to one command that also runs
  the skill's `romdiff.py`, `batches.py lint` (story gate) and `tests/test_gfx.py`. Two lines of `docs/polish.md` are open. Not seen in the game yet: title halves joining at x 384, the menu words on their 3D quads.
- **Limits for text edits:** pixels, not letters: `python -X utf8 tools/subs.py fit <box> "text"`. A `result` row must fit three
  layouts, the tightest being `draw`: 304 px x 2 lines, and 172 px x 5 lines. `card` rows need exactly two `[n]`.
- **Open bugs:** none.
- **Not verified:** the text engine on real hardware. Keyboard input in the PCSX-Redux window (needs window focus, not tried).
  Fighter frames (`CD/*/*.C`) are not decoded; no lettering seen on them. Whether the standard edition (SLPS-00262) has the
  same data track is unknown.
- **Waiting on the user:** nothing that stops work. Agent defaults to confirm or change: D10 (subtitle the voiced talk), D11 (no
  subtitles for the theme song and fight shouts), D12 (which voiced lines count as dialogue) and D14 (font of the added text) in
  `docs/decisions.md`.
