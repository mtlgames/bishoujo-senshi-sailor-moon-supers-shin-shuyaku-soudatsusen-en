# Bishoujo Senshi Sailor Moon SuperS: Shin Shuyaku Soudatsusen (PlayStation, SLPS-00260) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: its SKILL.md); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 tools/build.py` -> build/sailormoon_en.bin + .cue (Track 01 only, same size as the original or it stops; the .cue uses the audio tracks in `rom/`)
- Check:    `python -X utf8 tools/check.py` (tests, `tools/batches.py lint` with the story gate, width gate, `docs/polish.md` ticked, side by side in about 20 s; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/sailormoon_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (until a build exists, use the original .cue in `rom/`)
- Setup:    `python -X utf8 tools/check_setup.py` (doctor + smoke on the original disc)
- Warp:     `python -X utf8 tools/scenes.py [--original] ['talk_mo_.*' ...]` -> savestate + proof shot per scene in `work/states/` (all 238 without a name). Scenes: `tools/debug/scenes.lua`; how it works and the RAM map: `docs/re/debug.md`. Never ask the user to play to a scene
- Code:     `python -X utf8 tools/mips.py fn ENDI 800686f8` | `refs 8005E448` (listings with resolved addresses; who touches an address)
- Text fit: `python -X utf8 tools/subs.py check` (every row against its box, then the width gate) | `fit talk "Some text"` (one line). Box shots after a font or engine change: `python -X utf8 tools/torture.py`. Engine: `patch/subs.c`, `docs/re/subs.md`
- Graphics: `python -X utf8 tools/gfx.py work/gfx/en` (before / after PNG of every redrawn picture; wording in `script/graphics.tsv`)
- One line in the game: `python -X utf8 tools/build.py --qa 091_0_04="Some text"`, then warp to its scene
- Release:  `python -X utf8 tools/release.py --version X.Y --force` -> `release/*.zip` (every gate, xdelta vs the Track 01 .bin, re-applied and compared; about 3 min; zip README: `docs/patch-readme/`; never publish without the user)
- Playtest: `play.py` with `tools/debug/play.lua` (fights end as OUTCOME says), brief `docs/playtester-brief.md`, findings `docs/bugs.md`
- Disc:     `python -X utf8 tools/disc.py extract|tims|render|voices` (files -> `work/disc/files/`; the game's formats as functions)
- Clean:    `python -X utf8 tools/clean.py`

## Paths
- Original disc: `rom/Bishoujo Senshi Sailor Moon SuperS - Shin Shuyaku Soudatsusen (Japan) (Shokai Genteiban).cue` + 21 .bin tracks (gitignored; Track 01 is MODE2/2352 data, 02-21 CD audio; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Quote the name in shells.
- Tools (gitignored, this repo's own copies, all from the skill's `fetch_emu.py`; version and URL in each `SOURCE.txt`): `tools/pcsx/` PCSX-Redux QA fork (`--version qa-2`, https://github.com/mtlgames/pcsx-redux/releases/tag/qa-2), BIOS `tools/bios/scph5500.bin` (`psx-bios`), `tools/mkpsxiso/` v2.30, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0. Not from the skill: `tools/gcc-mips/` (compiler for `patch/`; unpack https://static.grumpycoder.net/pixel/mips/g++-mipsel-none-elf-14.2.0.zip).
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/{card,movies,voice}.tsv` (`tools/script.py` reads, writes, encodes; `extract` refreshes the card's Japanese and keeps the English). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: the plugin's agent types (`translate-retro-game:<type>`), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose. Independent reviews: the skill's `scripts/review_agent.py` with `claude:claude-opus-5-6:high`.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Boot: the opening movie starts by itself; Start skips it, Start again on the title opens the menu, circle confirms (`tools/routes/boot.txt`, menu up by frame 2000).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
