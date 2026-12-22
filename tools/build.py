"""build.py: the disc from its unpacked files -> build/sailormoon_en.bin + .cue.

    python -X utf8 tools/build.py

Only Track 01 (data) is built; the .cue points at the original audio tracks in rom/."""
import os
import subprocess
import sys
from pathlib import Path

import check_rom
import disc

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom"
OUT = ROOT / "build/sailormoon_en.bin"
SECTOR = 2352


def track01():
    return next(ROM.glob("*(Track 01).bin"))


def music_start(cue):
    """Sector of track 02's INDEX 01, counted from the start of the file that holds it."""
    index = cue.read_text(encoding="utf-8").split("TRACK 02")[1].split("INDEX 01")[1].split()[0]
    m, s, f = map(int, index.split(":"))
    return (m * 60 + s) * 75 + f


def pack(out,xml=ROOT / "work/disc/disc.xml"):
    """Track 01 from the tree beside xml. Same size as the original or it stops: the CD audio must not move."""
    disc.extract()
    exe = next(p for p in (ROOT / "tools/mkpsxiso").rglob("mkpsxiso*") if p.is_file())
    tmp = out.with_suffix(".tmp")
    cue = out.with_suffix(".tmpcue")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run([exe, "-y", "-o", tmp, "-c", cue, xml], cwd=ROOT, capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit(f"mkpsxiso failed ({r.returncode}): {r.stdout[-500:]}{r.stderr[-500:]}")
        size = track01().stat().st_size
        with open(tmp, "r+b") as f, open(track01(), "rb") as rom:
            # INDEX 01: mkpsxiso counts part of track 02's long pregap as data, so its INDEX 00 differs from the original
            moved = music_start(cue) - size // SECTOR - music_start(next(ROM.glob("*.cue")))
            if moved:
                sys.exit(f"the data track changed size: the CD audio moved by {moved} sectors")
            # the original's last sector is empty but carries stray ECC bytes; mkpsxiso writes zeros
            rom.seek(size - SECTOR)
            f.seek(size - SECTOR)
            f.write(rom.read())
            f.truncate(size)
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
        cue.unlink(missing_ok=True)


def write_cue(out):
    text = next(ROM.glob("*.cue")).read_text(encoding="utf-8")
    text = text.replace('FILE "', 'FILE "../rom/').replace(f"../rom/{track01().name}", out.name)
    out.with_suffix(".cue").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    check_rom.check()
    pack(OUT)
    write_cue(OUT)
    print(f"built {OUT.relative_to(ROOT)}")
