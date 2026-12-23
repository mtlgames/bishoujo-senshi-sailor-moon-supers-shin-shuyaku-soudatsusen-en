# Graphics text survey

Every Japanese element drawn as pixels. Offsets are file offsets on the disc. Method: every TIM on the disc rendered
(`python -X utf8 tools/disc.py render work/gfx/orig`), every raw image file rendered with its own palette or in grey, the
movies sampled every 2 s, and an emulator tour of the original (title, options, player select, ability points, versus
select, practice, a story fight). **Verified** unless a row says otherwise. TIM offsets are asserted by
`tests/test_disc.py` (each row's `file offset`).

## Formats

- **TIM**, uncompressed, 4/8/16 bpp: everything in `DM/`. `.M` files = offset/size table in the first 0x200 bytes, then the
  TIMs (`TS.M` has no table, `SLS.M` at least one TIM off the grid at 0x41A4C). Same size in, same size out: patch in place.
- **`SC/P??.T`**: 256-colour CLUT (512 bytes), then 256x256 8bpp, uncompressed (65536 + 512 = the file size).
- **`SC/{AR,LN,TK}.H`**: 4bpp, 256 pixels wide, 748 rows. The first ~12 rows are not picture (**guess**: the palettes); the
  palette of each word is not mapped yet.
- **`TS.M` + `TS.D`**: the title menu letters. Each letter is a 32x32 TIM on its own 3D quad (`TS.D` is a chain of TMD models,
  id 0x41), so a menu entry has a fixed number of letter quads (**verified**: moving a TIM and its model's
  texture coordinates moves the letter).
- **`BG/*.M`, `*.E`**: 256-wide 8bpp stages. **`CD/*/EH*.B`**: 256-wide 4bpp effects. **`CD/*/*.C`**: fighter frames, own packing.
- **`DM/SF/*`**: LZSS portraits (`voice.md`).

## Rows to redraw

| # | File offset | Size, bpp | Japanese | Meaning | Screen |
|---|---|---|---|---|---|
| G1 | `DM/TI/TMO.M` 0x200 | 384x240, 16 | 美少女戦士セーラームーン (logo), 真・主役争奪戦 with kana, © 武内直子・講談社・テレビ | logo, subtitle, copyright line | title, left part |
| G2 | `DM/TI/TMO.M` 0x2d214 | 256x240, 16 | 朝日・東映動画 (rest of the © line); SuperS is English | copyright line | title, right part |
| G3 | G1 + G2 in `TCH.M` `TJP.M` `TMC.M` `TMR.M` `TVI.M` | same offsets | **another logo in each, in other colours**: 美少女戦士セーラー + ちびムーン, ジュピター, マーキュリー, マーズ, ヴィーナス; the other lines as G1, G2 | Sailor Chibi Moon, Jupiter, Mercury, Mars, Venus SuperS: the title takes the name of the last story winner (0x80059E5C) | title (scenes `title_*`) |
| G4 | `DM/TI/TS.M` 0x0 - 0x900 | 32x32, 4, each | 主役争奪戦 | story mode ("Battle for the Lead") | title menu |
| G5 | `DM/TI/TS.M` 0xb40 - 0x1440 | same | VSモード | Versus Mode | title menu |
| G6 | `DM/TI/TS.M` 0x1680 - 0x1f80 | same | 練習モード | Practice Mode | title menu |
| G7 | `DM/TI/TS.M` 0x21c0 - 0x2ac0 | same | オプション | Options | title menu |
| G8 | `DM/OP.M` 0xdec0 | 144x80, 4 | 難易度時間設定, サウンド, キー設定 | Difficulty & Time, Sound, Controls | options |
| G9 | `DM/OP.M` 0xf580 | 144x80, 4 | かんたんオートの説明, マニュアル (EXIT is English) | Easy Auto help, Manual | options, controls |
| G10 | `DM/OP.M` 0x8a80 | 224x192, 4 | パンチ弱 パンチ強 キック弱 キック強 難易度 時間 サウンド; なかよし かんたん ふつう むずかしい なし(∞) 99秒 60秒 30秒 モノラル ステレオ | option names and values | options |
| G11 | `DM/OP.M` 0x10c40 + 0x1fe60 | 256x240 + 64x240, 8 | 必殺技A/B/C, 超必殺技, L/Rボタン+弱or強ボタン, 弱ボタン, 強ボタン, four lines of help | how Easy Auto specials work | options, Easy Auto help |
| G12 | `DM/SLS.M` 0x5400 | 72x24, 4 | マニュアル? | Manual? | player select |
| G13 | `DM/SLS.M` 0x57a0 | 72x24, 4 | オート? | Auto? | player select |
| G14 | `DM/SLS.M` 0x6e00 | 64x128, 8 | パンチ キック 投げ技 防御 体力 おちゃめ 必殺技 超必殺技 | Punch, Kick, Throws, Defense, Stamina, Playful, Specials, Super | ability points |
| G15 | `DM/SLS.M` 0x9020 | 64x16, 4 | のこり | points left | ability points |
| G16 | `DM/SLS.M` 0x9260 | 64x16, 4 | 終了 | Done | ability points |
| G17 | `DM/SLV.M` 0x1640 | 256x208, 4 | ten name plates: スーパーセーラームーン ... セーラーサターン | the ten Senshi | player select, talk |
| G18 | `DM/ED.M` 0x200 | 256x208, 4 | the same ten plates | copy of G17 | talk after the fight, report card |
| G19 | `DM/STF.M` 0x200 - 0x7a340 | 14 pages 320x240, 4 | staff roll, all Japanese | credits (D3: English) | credits |
| G20 | `SC/P??.T`, ten files | 256x226 used, 8 | move list: name, 3-4 moves, (右向きの場合), パンチ, キック, 強パンチ, ジャンプ中 | move lists | pause in practice mode only; elsewhere pause shows PAUSE (English). Loaded by `LOAD.B` |
| G21 | `SC/AR.H` `LN.H` `TK.H` rows ~435-748 | 256 wide, 4 | ten names セーラームーン ... セーラーサターン | winner's name | end of round |
| G22 | `SC/LN.H` rows ~275-435 | same | 第1回戦 第2 第3 延長戦 はじめて! そこまでよ! 引き分けよ! 時間切れよ! 勝ったのは | Luna as announcer | fight |
| G23 | `SC/TK.H` rows ~275-435 | same | はじめ そこまで 引き分け 時間切れ 勝者 | Tuxedo Mask as announcer | fight |
| G24 | `MV/SLOP.STR` about 0:24-0:26 | movie | 美少女戦士セーラームーン SuperS | logo | opening movie |

Movie dialogue is in `movies.md`, not here. G22/G23 names (LN = Luna, TK = Tuxedo Mask, AR = Artemis) are **verified**: the
announcer number 0x80059F3C picks the file (`debug.md`); `AR.H` has English calls (ROUND 1, KO, TIME UP), which also give the English lettering.

## Already English, leave alone

PLAYER SELECT, STAGE SELECT, ABILITY CASTOMIZE SYSTEM (`DM/SLS.M` 0x3540 + 0x3d00; the original's typo, fix it to CUSTOMIZE),
1P/2P/COM, OPTION, REPORT CARD, CONTINUE ?, GAME OVER (`DM/ED.M`), NOW LOADING (`LDM.TIM`, `BG/LUNAP.TIM`), HUD names (Moon,
Mercury ...), CONGRATULATION!! (win movies; "CONGRATULATIONS" would need footage, leave).

## Looked at, no readable Japanese

- `BG/*.M` and `*.E` (all 20): bookshelves, a shrine, name plaques in a dojo (`JP.M`), a shop front: scenery at a few pixels
  a letter.
- `CD/*/EH*.B` (all 10): `EHMZ.B` has round fire seals with kanji and Sanskrit signs, which are Mars's spell art. Keep.
- `DM/SF` portraits: all 243.
- **Not decoded:** the fighter frames `CD/*/*.C` and `CD/CB/UMA.B`. Nothing in the fights seen so far shows lettering
  on them. Check again in the phase 8 fights.

## The redraws

All rows are redrawn by `tools/gfx.py` (wording: `script/graphics.tsv`); `python -X utf8 tools/gfx.py work/gfx/en` writes a
before / after PNG of each. What the pictures needed:

- **Title (G1-G3):** two 16-bit halves of one 640x240 screen, so a pixel is half as wide as high. All six titles have the same
  pillars, sky and statue, pixel for pixel (`TVI` lies one pixel further left, the left pillar of `TMO` two further right); only the
  planet differs (`PLANETS`: its outline). So `background()` takes what one logo hides from the others, and blurs only what all six
  hide. The statue is a layer of its own (`STATUE`: its outline, drawn by hand; `statue()`), put in before the planet is filled. The
  old subtitle is the same in all six, so `subtitle()` finds its strokes by colours that hold in every title. The official English is "Sailor Moon SuperS" (D5); SuperS was English already.
- **Title menu (G4-G7):** five 32x32 quads a word, two letters on each: at most ten letters. The TIMs and the models of `TS.D` go in
  the same order (208 bytes a model, 0x240 a TIM). In the original, VERSUS and PRACTICE load their last three letters to the same place
  in VRAM; `title_menu()` and `title_models()` move PRACTICE's to 904-927,320, which is empty on the title. TIMs 20-32 are the
  letters of 1P VS 2P / 1P VS COM.
- **Calls (G22, G23):** the three files share one grid of 32-pixel rows, so Artemis's English calls are copied into the others.
  The first 268 rows (palettes, status bar) stay each file's own; the fighters' names there are the game's own Latin lettering (D15).
- **Credits (G19):** pages 6 and 11 have their palette in another order.
- **Ability plates (G14):** the art repeats every 29 rows (two plates), so another copy gives the pixels a word hid.
- **Move lists (G20):** one frame and one palette in all ten; the lower right corner comes from Neptune's, where no word lies on it.
- **Old ink:** `tests/test_gfx.py` draws every paletted picture with the new lettering off and fails on what is left of the old. For
  the title logos it checks only that the statue is grey, for the movie only the sky under the logo: look at the pictures too.
- **CUSTOMIZE:** the U is made of the O of the same word.
- **Opening movie (G24):** frames 354-401 (numbers in the sector headers; ffmpeg's index + 1). `tools/mdec.py` recodes only the
  macroblocks under the logo; every other one keeps its coded values, and each frame stays in its own sectors. The moon and the Earth
  are circles in every frame (`MOONS`, `EARTHS`, fitted to the pixels no letter hides), so what the letters hid is filled side by side.
