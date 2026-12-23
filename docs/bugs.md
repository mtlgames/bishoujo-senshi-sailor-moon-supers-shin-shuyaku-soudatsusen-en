# Bugs

What the agent playtests found on a release candidate. `tools/release.py` wants every line ticked: fixed, or ruled with the reason.

## Playtest of 2026-12-23 (build 366da8f7, fixes in the build after it)

Eight players (`docs/playtester-brief.md`; sessions and reports in `work/play/`): story from a cold boot to the credits with each of the six heroes,
losing, drawing and continuing, and all other modes and options. No freeze, no Japanese left, no wrong name.

- [x] Report card after a real fight (all eight players) - text - two stray lines, 128 px wide, under text lines 1 and 3. Fixed: `card_line()` in
  `patch/subs.c` writes all 16 rows the card shows, as the original does. The tour had missed it because its warps skip the fight; the scene
  `card_after_fight` goes through one now. The original on the same route is clean, and so is the new build.
- [x] `chibi` 0026, 0003, `moon` 0003 - wording - "I" left alone at a line's end. Fixed: "I" and "a" go to the next line with their word (11 lines).
- [x] `jupiter` 0037 - wording - report card `card_artemis_3`, "Press away from your opponent / to guard." Fixed: "Hold the D-pad away from / your opponent to guard."
- [x] `mercury` 0018 - wording - `092_0_08`, "There's a 67 percent probability, but". Fixed: "My odds are 67 percent, but I believe I can win!"
- [x] `lose` 0024, 0012 - wording - GAME OVER, the coat's buttons read as commas in the subtitle. Fixed: the subtitle sits 20 pixels higher.
- [x] `lose` 0021 - wording - after a fight, the winner's subtitle touches her name plate. Fixed: 4 pixels lower.
- [x] `mars` 0027 - text - a loser's line ends about 9 pixels from the screen's right edge - ruled: stays. Her portrait and plate reach as far or
  farther, and a TV that cuts it cuts them too.
- [x] `moon` 0061 - wording - "I can't go relaxing now!" - ruled: stays, casual but idiomatic, and right for Sailor Moon.
- [x] `moon` 0068 - wording - "Sailor / Moon" split over two lines - ruled: stays. The boxes are narrow, and keeping every full name together makes
  the lines uneven or longer than the box.
- [x] `modes` 0059 - Easy Auto's R2 + Heavy gave no super move in two tries - ruled: not ours. The patch does not touch the fight's code (`GAME.B`
  is unchanged, `tests/test_build.py`), and the help screen says what the original's says.
