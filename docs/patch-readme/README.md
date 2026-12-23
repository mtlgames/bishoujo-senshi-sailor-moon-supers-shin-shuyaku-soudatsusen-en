# Bishoujo Senshi Sailor Moon SuperS: Shin Shuyaku Soudatsusen - English translation v{VERSION}

Unofficial English fan translation of the PlayStation fighting game (Angel, 1996). This zip holds a patch only, no game
data: you need your own dump of the Japanese disc. Please don't share or ask for patched games.

## What you need

A dump of the first press edition (Shokai Genteiban, SLPS-00260) in 21 tracks, one .cue and 21 .bin files, as listed by Redump.
Only Track 01 is patched. It must be exactly this file:

    Bishoujo Senshi Sailor Moon SuperS - Shin Shuyaku Soudatsusen (Japan) (Shokai Genteiban) (Track 01).bin
    {BASE}

The standard edition (SLPS-00262) was not tested. If its Track 01 has the same SHA-1 the patch works on it, otherwise it doesn't.

## How to patch

1. Make a copy of the folder with your dump. Work in the copy.
2. Apply `SailorMoonSuperS_EN_v{VERSION}.xdelta` to the Track 01 .bin, with an xdelta3 tool such as Delta Patcher, or on the command line
   (put your Track 01 file in place of `track01.bin`):

       xdelta3 -d -s track01.bin SailorMoonSuperS_EN_v{VERSION}.xdelta patched.bin

3. Give the patched file the name of the original Track 01 .bin, so it takes its place in the copy. The .cue and the other 20 tracks
   (music) stay as they are.
4. Open the .cue in your emulator.

The patched Track 01 is {PATCHED}.

Start the game from a cold boot. Savestates made with the Japanese version carry its old text and code and don't work with the patch.

## Translation status

| Part | Status |
|---|---|
| Story: opening quarrel, talk before and after every fight, ruins movies, victory movies | English subtitles (the voices stay Japanese) |
| Report cards, continue, game over | English |
| Title logos, menus, options, player select, ability points, move lists | redrawn in English |
| Credits | English |
| Shouts and announcer calls in fights, theme song | left in Japanese voice, not subtitled |

The voiced lines have no text in the original game. They were transcribed by speech recognition and then translated, so a line that
was misheard may have slipped through. Corrections are welcome.

## Tested with

The PCSX-Redux emulator with a Japanese BIOS, from the title to the credits with all six heroes. Not tested on a real PlayStation.

## Known issues

- On the title screen the winged horse behind the subtitle looks a little soft: the original art under the Japanese logo is not on the disc.
- The status bar in fights says "Chibimoon", the original game's own lettering; everywhere else she is Chibi Moon.

Bug reports: https://github.com/mtlgames/bishoujo-senshi-sailor-moon-supers-shin-shuyaku-soudatsusen-en/issues

## Credits

Translation, tools and patch: minhnhattonthat (https://mtlgames.org), made with extensive AI assistance (Claude by Anthropic).
The game is (c) Angel and its licensors. This project is not affiliated with them.

Fonts: Russo One, (c) 2011-2012 Jovanny Lemonad, and Racing Sans One, (c) 2012 Pablo Impallari and Rodrigo Fuenzalida, both under the
SIL Open Font License 1.1 (http://scripts.sil.org/OFL); Helvetica and New Century Schoolbook from the X.Org 75 dpi fonts, under this notice:

    Copyright 1984-1989, 1994 Adobe Systems Incorporated.
    Copyright 1988, 1994 Digital Equipment Corporation.

    Adobe is a trademark of Adobe Systems Incorporated which may be
    registered in certain jurisdictions.
    Permission to use these trademarks is hereby granted only in
    association with the images described in this file.

    Permission to use, copy, modify, distribute and sell this software
    and its documentation for any purpose and without fee is hereby
    granted, provided that the above copyright notices appear in all
    copies and that both those copyright notices and this permission
    notice appear in supporting documentation, and that the names of
    Adobe Systems and Digital Equipment Corporation not be used in
    advertising or publicity pertaining to distribution of the software
    without specific, written prior permission.  Adobe Systems and
    Digital Equipment Corporation make no representations about the
    suitability of this software for any purpose.  It is provided "as
    is" without express or implied warranty.
