# Skill gotchas

- SKILL.md (Step 0.2): `setup_repo.py --rom` hashes one file; for a multi-track disc add the other tracks to `rom.sha1` by hand (`check_rom.py` reads any number of lines).
- SKILL.md (Step 0): fetch before the first push; a bot may already have pushed cover art to the new repo's `main`.
- platform-ps1.md (Text): a Shift-JIS scan that wants a share of kana per match misses lines padded with full-width spaces (0x8140); strip the padding before counting.
- platform-ps1.md (Text): a PS1 game can have no strings at all where you expect them: story dialogue may be drawn into STR movies. Check VRAM in the dialogue (24-bit frames at 0,0) before hunting for a font.
- emulator-qa.md (sheet.py): tiles take the first frame's size, so a run that starts with a 256x240 or shorter boot frame crops all later frames; pass `--crop 0,0,320,240`.
- translation.md (Voiced FMV): faster-whisper 1.2.1 fails with some PyAV versions (`metadata_errors`); pass it a numpy array read with `wave` instead of a path.
- platform-ps1.md: Sony VAB sample bodies may not follow the header directly; if they end at the end of the file, count back from there.
- emulator-qa.md (Debug tool) / `scene_states.py`: `regen` never passes `--debugger`, so a PS1 warp with `L.on_exec` fails every scene with a Lua error. `tools/scenes.py` here wraps `emu_run` to add it; an `--emu-arg`/`--debugger` option in the script would be better.
- emulator-qa.md (Debug tool): on a PS1 game whose main loop calls `run_overlay(id)`, the best warp is one exec hook on that function: rewrite `a0` (which overlay) and `ra` (where the main loop goes on) on its first call. No waiting for a safe screen, and the game's own flow follows.
- emulator-qa.md (PCSX-Redux): only pad 1 is connected; overriding `slots[2]` does nothing. For 2P screens copy 1P's BIOS pad buffer into 2P's in an exec hook just before the game reads it.
- emulator-qa.md (Debug tool): press buttons per screen number (state variable), not per frame, and let the warp call `L.stop()` once the scene is reached: runs end early and survive timing changes.
- SKILL.md: with several projects on one machine the shared emulator slots (`EMU_SLOTS`) are the bottleneck, not frames: run scene pools in the background and expect minutes of queueing.
- platform-ps1.md (disc): from a multi-.bin dump (redump), `dumpsxiso` on Track 01 alone gives junk DA WAVs but a data track that rebuilds; truncate the mkpsxiso image to Track 01 and point the .cue at the original audio tracks. Compare sizes by track 02 INDEX 01, not INDEX 00: mkpsxiso counts pregap padding as data.
- platform-ps1.md (sound): voice banks can hold a SEP (`pQES`) whose sequences are the spoken lines (program change + notes = samples with start times). Parse it before transcribing: whole lines recognise far better than single samples, and the order, speaker and timing come free.
- translation.md (Voiced FMV): when several movies share one music track, the sample-wise median of their soundtracks is the music; subtract it and speech recognition gets the voice alone.
- translation.md (Voiced FMV): faster-whisper on Windows without CUDA: `pip install --target DIR --no-deps nvidia-cublas-cu12 nvidia-cudnn-cu12` and `os.add_dll_directory` on both `bin` folders; `BatchedInferencePipeline` with one `clip_timestamps` entry a line does 350 lines in under 3 minutes.
- platform-ps1.md (disc): the last sector of a data track can be empty with stray ECC bytes that mkpsxiso writes as zeros (24 bytes here); copy that sector from the dump to get byte identity.
- graphics.md (Lettering): `rectcover.py` needs a rect per label; for a repo that draws with a script, a test that runs the drawing code with the text function mocked out and looks for old ink connected to cleared pixels needs none, and comparing sibling pictures with the same frame also finds frame pixels the clear rect cut.
