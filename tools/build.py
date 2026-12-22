"""build.py: the disc from its unpacked files and script/*.tsv -> build/sailormoon_en.bin + .cue.

    python -X utf8 tools/build.py [--qa ID=TEXT ..]     # --qa: other text for a row, to test a box

Only Track 01 (data) is built; the .cue points at the original audio tracks in rom/."""
import os
import re
import subprocess
import sys
from pathlib import Path

import check_rom
import disc
import subs

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom"
OUT = ROOT / "build/sailormoon_en.bin"
XML = ROOT / "work/disc/disc.xml"
SECTOR, DATA = 2352, 2048


def track01():
    return next(ROM.glob("*(Track 01).bin"))


def music_start(cue):
    """Sector of track 02's INDEX 01, counted from the start of the file that holds it."""
    index = cue.read_text(encoding="utf-8").split("TRACK 02")[1].split("INDEX 01")[1].split()[0]
    m, s, f = map(int, index.split(":"))
    return (m * 60 + s) * 75 + f


def pack(out, xml=XML):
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


def edited(files):
    """A layout like disc.xml with other contents for some root files {name: bytes}. The padding at the end of the data
    track gives up the sectors they grow by."""
    xml, grown = XML.read_text(encoding="utf-8"), 0
    for name, data in files.items():
        (ROOT / "work/build").mkdir(parents=True, exist_ok=True)
        (ROOT / "work/build" / name).write_bytes(data)
        sectors = lambda n: (n + DATA - 1) // DATA
        grown += sectors(len(data)) - sectors(len(disc.read(name)))
        xml, n = re.subn(rf'<file name="{re.escape(name)}"', rf'\g<0> source="../build/{name}"', xml)
        assert n == 1, name
    xml, n = re.subn(r'<dummy sectors="1201"', f'<dummy sectors="{1201 - grown}"', xml)
    assert n == 1
    out = XML.with_name("edited.xml")
    out.write_text(xml, encoding="utf-8")
    return out


def write_cue(out):
    text = next(ROM.glob("*.cue")).read_text(encoding="utf-8")
    text = text.replace('FILE "', 'FILE "../rom/').replace(f"../rom/{track01().name}", out.name)
    out.with_suffix(".cue").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    args = sys.argv[1:]
    if any(a != "--qa" for a in args[::2]) or not all("=" in a for a in args[1::2]) or len(args) % 2:
        sys.exit(__doc__)
    qa = dict(a.split("=", 1) for a in args[1::2])
    check_rom.check()
    disc.extract()
    if bad := subs.lint(subs.rows()):
        sys.exit("\n".join(bad))
    texts = [r | {"en": qa.pop(r["id"], r["en"])} for r in subs.rows()]     # --qa text may be too long on purpose
    if qa:
        sys.exit(f"no such row: {', '.join(qa)}")
    pack(OUT, edited({f"{name}.B": subs.patch(name, texts) for name in subs.MODULES}))
    write_cue(OUT)
    print(f"built {OUT.relative_to(ROOT)}")
