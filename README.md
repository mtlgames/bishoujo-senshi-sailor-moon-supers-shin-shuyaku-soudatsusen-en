# Bishoujo Senshi Sailor Moon SuperS: Shin Shuyaku Soudatsusen English translation

Unofficial English fan translation of **Bishoujo Senshi Sailor Moon SuperS: Shin Shuyaku Soudatsusen** (PlayStation,
Angel, 1996): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story: opening quarrel, talk before and after every fight, ruins movies, victory movies | English subtitles (the voices stay Japanese) |
| Report cards, continue, game over | English |
| Title logos, menus, options, player select, ability points, move lists | redrawn in English |
| Credits | English |
| Shouts and announcer calls in fights, theme song | left in Japanese voice, not subtitled |

The voiced lines have no text in the original game: they were transcribed by speech recognition, then translated.

Known issues: [the patch's README](docs/patch-readme/README.md#known-issues) and [Issues](../../issues). Tested in the PCSX-Redux
emulator, not on a real PlayStation. The patch is for the first press edition, SLPS-00260 (Track 01: 276,795,120 bytes, CRC32 `997BF5E0`,
MD5 `d798f49c70d02e5c86ec754a65d4a1e8`, SHA-1 `c9a22fb9324b9bbedf0111f8e0f282ffd796eebb`). Start it from a cold boot: savestates
of the Japanese version don't work with it. No pre-patched game is offered here.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs your own dump of the Japanese game, Python 3.12+ with Pillow and numpy, and two tools unpacked into `tools/`:
[mkpsxiso 2.30](https://github.com/Lameguy64/mkpsxiso/releases/tag/v2.30) in `tools/mkpsxiso/` and the
[MIPS compiler](https://static.grumpycoder.net/pixel/mips/g++-mipsel-none-elf-14.2.0.zip) in `tools/gcc-mips/`.

```sh
git clone https://github.com/mtlgames/bishoujo-senshi-sailor-moon-supers-shin-shuyaku-soudatsusen-en
cd bishoujo-senshi-sailor-moon-supers-shin-shuyaku-soudatsusen-en
# copy your dump (.cue and 21 .bin tracks, first press edition) to rom/, named as in rom.sha1
#   (the build refuses any other dump)
python -X utf8 tools/build.py                          # -> build/sailormoon_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Angel's and is included only so
the translation can be checked against it. The game is (c) Angel and its licensors; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
