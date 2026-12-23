# Visual-QA reviewer brief - Sailor Moon SuperS: Shin Shuyaku Soudatsusen (PlayStation)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- `talk_*`, `win_*`, `lose_*`, `draw_*`, `victory_*`: the talk is voiced only, so the original shows no text there; the white
  outlined subtitles are added. A subtitle may lie over a portrait's shoulder or a name plate's edge, but its own letters must all be readable;
- lettering the original already had in English, whatever its style: PLAYER SELECT, OPTION, EXIT, CONTINUE ?, GAME OVER, REPORT
  CARD, STAGE SELECT, NOW LOADING, PAUSE, ROUND / FIGHT / KO / DRAW / TIME UP, CONGRATULATION!!, the status-bar names ("Chibimoon"),
  1P / 2P / COM, "SuperS" on titles and blue backgrounds;
- "CONGRATULATION!!" without an S, and the title's soft statue head: known, waived in `docs/polish.md`;
- CONTINUE ? is almost white behind the subtitle, so only the letters' black outline sets them off. Checked at 6x: no line runs
  through the letters there or on GAME OVER;
- title menu: the selected row (STORY) wobbles, so its letters are squeezed; the original's top row does the same;
- the white flash over the opening logo (same frames in the original); the small orange mark at Tuxedo Mask's jacket on GAME
  OVER is a button;
- scrolling movies (`ruins_*`, `story_intro`): lines cut at the top or bottom edge of the picture are scrolling in or out;
- "Vocals ?" in the credits: the original says 歌 ？;
- credits pages mid-fade; the first frames of a movie as coloured noise; a sheet's plain purple cells (empty places);
- `fight_*`, `opening*`, `demo` sheets: look only for Japanese letters or broken graphics, on the fighters and effects too. Mars's
  round seals with kanji are her spell art (kept).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
