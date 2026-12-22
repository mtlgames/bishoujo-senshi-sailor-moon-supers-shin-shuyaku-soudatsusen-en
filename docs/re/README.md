# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `text.md` | where text is, `ENDI.B` strings and pointers, BIOS-font drawing, overlays, main loop, space, prior work | verified, guesses marked |
| `graphics.md` | graphics-text survey (rows G1-G24), image formats | verified, guesses marked |
| `movies.md` | the 14 STR movies: scrolling dialogue, speech, re-encoding | verified, guesses marked |
| `debug.md` | the debug warp: story, fight and menu globals, screen numbers, what leads to which screen | verified |
| `voice.md` | speech without text: sound banks, portraits, lip-sync tables | verified, guesses marked |
| `subs.md` | the added English text engine: hooks, free RAM and VRAM, movies, boxes | verified, not on hardware |
