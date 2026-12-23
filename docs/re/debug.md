# Debug warp: the globals and screens behind it

`tools/debug/warp.lua` boots cold, waits for the main loop's first `run_overlay(4)` (TITL, frame ~429), and rewrites
that call: other globals, another overlay in `a0`, and in `ra` the place where the main loop goes on after it. The game
then runs by itself. The scenes are in `tools/debug/scenes.lua`, their proof flags in `tools/debug/scenes.tsv` (written by `tools/debug/list_scenes.lua`).

```
python -X utf8 tools/scenes.py talk_mo_mc            # state + proof shot in work/states/
python -X utf8 "$(python tools/skill.py)/scripts/emu.py" GAME.cue --out work/qa/warp --debugger \
    --script tools/debug/warp.lua --var "SCENE='talk_mo_mc'" --frames 9000 --sheet      # the same with your own shots
```

The run ends when the scene is reached; `--var STAY=1` runs on, `--var TRACE=1` logs every state change with its frame.
`python -X utf8 tools/mips.py fn ENDI 800686f8` and `refs 8005E448` list the code behind each fact below.

## Globals (all halfwords unless noted; **verified** by poking them and watching the screen)

| Address | Meaning |
|---|---|
| 0x8005E400 (word) | result of the last overlay. TITL: 0 plays the opening movie, 2 goes straight to the title. HIRO: 1 continues a story, else a new one |
| 0x8005CA4C | mode: 0 story, 1 versus, 2 practice (settles the guess in `text.md`) |
| 0x80058CEE | versus: 1 = against the computer (VSCO), else VS2P |
| 0x80058CE4, 0x80058CE6 | 1P and 2P fighter: 0 Moon, 1 Mercury, 2 Mars, 3 Jupiter, 4 Venus, 5 Chibi Moon, 6 Pluto, 7 Neptune, 8 Uranus, 9 Saturn |
| 0x80058CB4 | story progress: 10 opponents still to beat, -1 = beaten. Slots 0-5 Inner, 6-9 Outer Senshi. Values are not fighter ids: id -> value is `4 6 3 2 7 5 1 9 8 0` (`ENDI.B` 0x8006BE48) |
| 0x8005E448 | winner of the fight: 1 = 1P, 2 = 2P, 0 = draw |
| 0x80059F3C | announcer and report-card speaker: 0 Tuxedo Mask, 1 Luna, 2 Artemis (settles the guesses in `text.md`, `graphics.md`). Artemis's calls (`SC/AR.H`) are English |
| 0x80059E5C | who won the story last: picks one of the six title pictures |
| 0x80093210, 0x80093212 | GAME: life of 1P, 2P |
| 0x8009309C (word) | GAME: time left, 10000 a second |
| 0x8009321C, 0x8009321E | GAME: rounds won |
| 0x800989E4, 0x80097968 | GAME: phase (0 intro, 1 fighting, 2 end of round) and step inside the phase |
| 0x8006E15C | ENDI: 0 / 1 = which of her two lines 2P says after winning (group of bank `07`). Bank `08`: group 0 after a win or a loss, group 1 after a draw (seen on all pairings) |
| 0x80058CE8, 0x80058CF0 | GAME reads them before it handles the L / R buttons of 1P: Easy Auto (**guess**; `tour.lua` sets both) |

## Screen variables

TITL 0x80076094, HIRO 0x8008867C, VS2P 0x80087964, VSCO 0x80087404, TRAN 0x80082464, OPTI 0x8006FE48, ENDI 0x800717A0.
Bit 15 set = the screen is being set up; setting it again redraws the screen (the report-card viewer does this).

| Overlay | Values |
|---|---|
| HIRO, VS2P, VSCO, TRAN | 0 loading (HIRO: and the intro movie), 0xA player select, 2-3 Manual?/Auto?, 4 ability points, 5 stage select; HIRO: 0xD talk; 6 VS, 0xB leaving |
| OPTI | 1 menu, 0x64 difficulty and time, 0x6E sound, 0x78 controls, 0x79 Easy Auto help |
| GAME (phase 0) | 7 "round n", 9 "begin" |
| GAME (phase 2) | 2 "time up" / "that's it", 4 "draw", 3-4 "the winner is", 6 the winner's name |
| ENDI | 1 talk, 0xA continue, 0xB game over, 0x14 report card, 0x16 movies and credits (`play_movie(name)` 0x80065D0C, credits 0x800673DC) |

## The QA tour (`tools/tour.py`, `tools/debug/tour.lua`)

A cold boot per scene, one sheet each in `work/qa/tour/<scene>/`. `tour.lua` takes a picture of every voice line (named by its id) and logs
what `text()` in `patch/subs.c` draws; `tour.py` fails a scene whose lines are not drawn in full as the script has them. A finished
scene is skipped until the build changes, so a killed run goes on where it stopped. The emulator slots are shared with other
projects: all scenes take about half an hour, run them in the background. `gate` is the check of phase 8.

After a text change: build, `tour.py` (or only the scenes `qa_gate.py scope work/qa/manifest.tsv` names, with `--again`), `tour.py init`,
`qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks`, `vqa.py` on the new chunks, `tour.py gate`.

## Flow facts

- **The report card comes after every won story fight.** A lost fight and a draw go to CONTINUE ? and GAME OVER instead.
- After the 5th win (all Inner Senshi) the ruins movie plays, after the 9th the victory movie and the credits
  (settles the guess in `movies.md`).
- The move list opens on pause in practice mode only (GAME 0x800621FC checks mode 2). A fight has up to 4 rounds.
- HIRO draws the next Inner opponent at random (`rand() % left`, stored at 0x8006858C); the Outer ones come in a fixed order.
- The talk before a fight and the one after a win have their own portraits for each pairing. After a loss or a draw there
  is one set for each fighter.
- `draw_line(string, x, y)` 0x80067998 is called three times a card: x 0x300 y 0xF0, x 0x200 y 0x1F0, x 0x300 y 0x1F0.
  The viewer scenes (`cards_*`) replace the string with each of the 27 comments, whatever the statistics say.
- Menus read the BIOS pad buffers directly (VS2P: 0x80087990, 2P 0x800879B8). The emulator has one pad, so the warp copies 1P's.
