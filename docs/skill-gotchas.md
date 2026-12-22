# Skill gotchas

- SKILL.md (Step 0.2): `setup_repo.py --rom` hashes one file; for a multi-track disc add the other tracks to `rom.sha1` by hand (`check_rom.py` reads any number of lines).
- SKILL.md (Step 0): fetch before the first push; a bot may already have pushed cover art to the new repo's `main`.
- platform-ps1.md (Text): a Shift-JIS scan that wants a share of kana per match misses lines padded with full-width spaces (0x8140); strip the padding before counting.
- platform-ps1.md (Text): a PS1 game can have no strings at all where you expect them: story dialogue may be drawn into STR movies. Check VRAM in the dialogue (24-bit frames at 0,0) before hunting for a font.
- emulator-qa.md (sheet.py): tiles take the first frame's size, so a run that starts with a 256x240 or shorter boot frame crops all later frames; pass `--crop 0,0,320,240`.
- translation.md (Voiced FMV): faster-whisper 1.2.1 fails with some PyAV versions (`metadata_errors`); pass it a numpy array read with `wave` instead of a path.
- platform-ps1.md: Sony VAB sample bodies may not follow the header directly; if they end at the end of the file, count back from there.
