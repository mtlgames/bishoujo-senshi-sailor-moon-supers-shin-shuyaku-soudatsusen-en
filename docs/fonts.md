# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/helvB12.bdf` | X.Org `font-adobe-75dpi` (Helvetica Bold 12, ISO10646-1) | Adobe / DEC permission notice, `fonts/helvetica-COPYING.txt` | yes; the notice has to be in the release's readme | all added text: subtitles, scrolls, report card (`tools/subs.py`) | outline added when drawn |
