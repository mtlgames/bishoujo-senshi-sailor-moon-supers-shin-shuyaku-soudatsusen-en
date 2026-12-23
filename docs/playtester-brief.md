# Playtester brief - Bishoujo Senshi Sailor Moon SuperS: Shin Shuyaku Soudatsusen (PlayStation, a 2D fighting game)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play until the first battle ends"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000 (PS1: + --bios FILE)
python -X utf8 $SKILL/scripts/play.py SESSION a                             # press A, wait 60 frames
python -X utf8 $SKILL/scripts/play.py SESSION "right*45"                    # hold right 45 frames (walk)
python -X utf8 $SKILL/scripts/play.py SESSION a a a --gap 200 --every 60    # cutscene: several pages, sheets
python -X utf8 $SKILL/scripts/play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. Buttons per system: `play.py --help`.
- Japanese PS1/PSP games usually confirm with circle, not cross; SNES RPGs often open the field menu with X or Y.
  Find the confirm and menu buttons on the first screens and write them in Notes.
- NDS: tap with `T<X>,<Y>`, the pixel straight off the 512x768 shot (bottom screen is the lower half); hold with
  `"T80,724*30"`.
- One to four presses per call. Batch presses only on a screen you understand (the 3rd item in a known menu); on a
  new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types often completes
  the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch A presses with a `--gap` long enough for a page to type out, plus `--every`
  so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside the scene:
  extra presses run on into the next menu and pick its default. Every page must be read in some shot; when one
  fell between shots, `--back 1` and replay with a smaller `--every`.
- Some games mix pages that advance on their own with pages that wait for A; there a batch of A presses skips the
  auto pages. Press once and wait first to learn which kind a scene uses; when batching, keep `--every` at most
  a quarter of `--gap`.
- Walking: hold a direction with `*FRAMES` and measure the speed on the first walk (pixels moved per frame), then
  size later walks from it.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try B, start, then `--back` and take another path.
  Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes
- Once per new menu, open each entry and back out; read every dialogue page. In action games, check menus,
  cutscenes and pause screens rather than spending the budget on hard sections.
- **Touch-driven (many NDS games):** A may do nothing; try A and a tap on the first text box. Every extra tap
  after the last page is a walk or a menu tap, so batch exactly as many taps as there are pages, or tap the hero.
  Tap-to-walk: short legs (a far tap past an obstacle does nothing), tap an NPC twice (walk there, then talk),
  rooms can scroll past the screen edge, and exits are often marked with arrows.
- **This game** (`$SKILL` = what `python tools/skill.py` prints). New session, straight to the title menu:
  `play.py SESSION --rom work/play/rc.cue --script tools/debug/play.lua --var "OUTCOME='win'" --wait 1000`, then `start --wait 700`:
  the menu flies in over the title. Circle (or Start) confirms, cross goes back, Start skips movies. The ability screen's cursor doesn't wrap:
  "down" ten times, then circle on Done.
- The cheat `play.lua`: a step that spends 4 seconds in one round ends that round with OUTCOME (win / lose / draw, 1P's side);
  shorter steps are plain play. It can't be seen in the picture; don't report it. Other outcome: a new session with `--state` from the old one.
- Story: opening movie with scrolling dialogue, player select, ability points, then per fight: talk (portraits, subtitles at the
  bottom), VS, fight (2 rounds won), loser's or winner's line, report card (it closes by itself after about 1100 frames). Five Inner Senshi, a movie in the
  ruins, four Outer Senshi, the victory movie, credits. Nearly all talk is voiced and passes by itself: don't press through it,
  wait with `--wait 900 --every 60` in the talk; `--wait 2400 --every 200` is enough for a fight.
- Player select, from Sailor Moon: left Mars, Jupiter; right Chibi Moon, Mercury, Venus. Ability screen: circle adds a point, cross takes it back.
  Start pauses a fight once FIGHT is gone; in practice it opens the move list, and Select there quits. CONTINUE ?: Start continues, waiting is "no".
- Several players run at once and share the scratchpad: put helper scripts in your own SESSION folder, never in the scratchpad.
- Don't run the repo's tools (`tools/*.py`); `play.py`, `emu.py` and `sheet.py` are enough.
- A sheet is big: read each one that can hold text once; skip those of a fight already seen.
- English in the original too, not bugs: status-bar names ("Chibimoon"), WINNER, FIGHT, NOW LOADING, PLAYER SELECT, the plates.
  Voice shouts in fights and the theme song are not subtitled on purpose (`docs/decisions.md` D11, D12).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
