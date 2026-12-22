# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Last build: none (`tools/build.py` comes in phase 3).
- **Done:** Phase 0 (2026-12-23): repo wired, emulator and disc tools fetched, dump hashes recorded (21 tracks), original
  disc boots headless to the title menu (`tools/routes/boot.txt`), pad input and Lua work, guard hook blocks the
  `sed -i` canary in session.
- **Next:** recon: extract Track 01 with `dumpsxiso` (`tools/mkpsxiso/`), file list, text encoding, pointers,
  graphics-text survey, earlier patches. Known so far: fighting game by Angel, 8 Mar 1996, boot file `SLPS_002.60`, tracks
  02-21 are CD audio. Seen on the original: logo and title menu entries in Japanese, story dialogue with face icons drawn
  over the scene without a box. How each is drawn (font or graphics) is not checked yet.
- **To check in recon:** GameFAQs lists a second serial, SLPS-00262, for a limited edition, while this first press dump
  (Shokai Genteiban) boots `SLPS_002.60`. Whether the standard edition's data track is the same is unknown.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (not tried: needs window focus, which a sibling project found
  an unattended launch can't get). Headless pad input is what the tools use.
- **Waiting on the user:** nothing.
