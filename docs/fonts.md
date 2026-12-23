# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/helvB12.bdf` | X.Org `font-adobe-75dpi` (Helvetica Bold 12, ISO10646-1) | Adobe / DEC permission notice, `fonts/helvetica-COPYING.txt` | yes; the notice has to be in the release's readme | all added text: subtitles, scrolls, report card (`tools/subs.py`); redrawn graphics (`tools/gfx.py`) | outline added when drawn |
| `fonts/helvB08.bdf` `helvB10.bdf` `helvB14.bdf` `helvR12.bdf` | X.Org `font-adobe-75dpi`, same family | same notice | yes; same notice | redrawn labels, move lists, credits (`tools/gfx.py`) | none |
| `fonts/ncenB14.bdf` | X.Org `font-adobe-75dpi` (New Century Schoolbook Bold 14) | same notice (in the file's header) | yes; same notice | subtitle on the title screen | outline added when drawn |
| `fonts/RussoOne-Regular.ttf` | Google Fonts, `ofl/russoone` | SIL OFL 1.1, `fonts/RussoOne-OFL.txt` | yes | title menu, Manual? / Auto?, winner's name | drawn as pixels, stretched, slanted |
| `fonts/RacingSansOne-Regular.ttf` | Google Fonts, `ofl/racingsansone` | SIL OFL 1.1, `fonts/RacingSansOne-OFL.txt` | yes | logos on the title and in the opening movie | drawn as pixels, stretched |
