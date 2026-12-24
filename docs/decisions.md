# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers for harness runs, except D4 (skill default).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-23 | Romanization source for names | official art, earlier patch, Hepburn | Official English where it exists, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first, abbreviate only as a flagged last resort |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards). Keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking |
| D7 | 2026-12-23 | Existing saves or savestates | - | None provided: build the debug tool |
| D8 | 2026-12-23 | Review agent | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high` |
| D9 | 2026-12-23 | Publishing | - | Never `gh release create`, never change the repo's visibility. The run ends at a built and verified release zip |
| D10 | 2026-12-23 | Voiced talk without text (portraits around each story fight, win movies) | subtitle it, leave it | Agent default, open to the owner: English subtitles. Nearly all of the story is in these lines |
| D11 | 2026-12-23 | Theme song in the opening movie, shouts during fights | subtitle, leave | Agent default, open to the owner: leave both. The song is not dialogue; shouts are too short to read in play |
| D12 | 2026-12-23 | Which voiced lines count as dialogue (`box` in `script/voice.tsv`) | all, only story talk | Agent default, open to the owner: subtitle `talk`, `movie`, `result` (won / lost) and `continue` (Tuxedo Mask, "play again"). Not `menu` calls and `count` (the screen says the same) nor `unused` |
| D13 | 2026-12-23 | Dialogue drawn into the scrolling movies | re-encode the movies, draw over them at run time | Agent default: draw at run time. Re-encoding puts about 66 MB of the game's footage in the patch |
| D14 | 2026-12-23 | Font of the added text | half-width 8 px, proportional | Agent default, open to the owner: proportional Helvetica Bold 12 with an outline, readable on every background |
| D15 | 2026-12-23 | "Chibimoon" in the status bar (`SC/{AR,LN,TK}.H`), while the winner call says "SAILOR CHIBI MOON" | redraw, keep | Agent default, open to the owner: keep. All ten status-bar names are the original game's own English lettering, each with its own shading; `glossary.md` rules the text we write |
| D16 | 2026-12-24 | Publishing v1.0 (replaces D9 for this release) | - | Owner, after a human QA session with no reports: "all good", publish. Repo made public, v1.0 on GitHub Releases |
