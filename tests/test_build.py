"""The unpacked disc, packed again with no edits, is the original data track; with the translation, only the text's bytes
change. Skipped without the dump."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import gfx
import mdec
import romdiff
import script
import subs


@unittest.skipUnless(any((ROOT / "rom").glob("*(Track 01).bin")), "no dump in rom/")
class Identity(unittest.TestCase):
    def test_track01_is_byte_identical(self):
        want = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if "(Track 01)" in line)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, "track01.bin")
            build.pack(out)
            with open(out, "rb") as f:
                self.assertEqual(hashlib.file_digest(f, "sha1").hexdigest(), want)

    def test_refuses_a_grown_data_track(self):
        tree = build.disc.extract()
        xml = (tree.parent / "disc.xml").read_text(encoding="utf-8")
        grown = xml.replace('source="files', f'source="{tree.as_posix()}').replace('"files/license', f'"{tree.as_posix()}/license')
        grown = grown.replace('<dummy sectors="1201"', '<dummy sectors="1202"')
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "disc.xml").write_text(grown, encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "moved by 1 sectors"):
                build.pack(Path(tmp, "out.bin"), Path(tmp, "disc.xml"))
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["disc.xml"])


# The pictures in each file that hold text (docs/re/graphics.md, "file offset")
TIMS = {"DM/TI/TS.M": range(0, 0x2D00, 0x240), "DM/OP.M": (0x8A80, 0xDEC0, 0xF580, 0x10C40, 0x1FE60),
        "DM/SLS.M": (0x3540, 0x3D00, 0x5400, 0x57A0, 0x6E00, 0x9020, 0x9260), "DM/SLV.M": (0x1640,), "DM/ED.M": (0x200,),
        "DM/STF.M": range(0x200, 0x7A341, 0x9640)}
LOGO = range(354, 402)      # frames of MV/SLOP.STR


def allowed(name, old, new):
    """The byte ranges of a file that the translation may change."""
    if name in TIMS:
        tims = {t[0]: t for t in build.disc.tims(old)}
        out = [range(tims[o][8] - len(tims[o][7]), tims[o][8]) for o in TIMS[name]]
        if name == "DM/TI/TS.M":        # PRACTICE's last three letters: another place in VRAM
            out += [range(k * 0x240 + 56, k * 0x240 + 60) for k in (12, 13, 14)]
        return out
    if name == "DM/TI/TS.D":        # their models' texture coordinates
        return [range(o + c, o + c + (4 if c == 4 else 2)) for k in (12, 13, 14) for f in range(4)
                for o in [k * 0xD0 + 0x2C + f * 0x20] for c in (0, 4, 8, 12)]
    if name.startswith("DM/TI/"):
        return [range(0x214, 0x214 + 384 * 480), range(0x2D228, 0x2D228 + 256 * 480)]
    if name.endswith(".T"):
        return [range(512, len(old))]
    if name.endswith(".H"):
        return [range(268 * 128, 748 * 128)]
    if name == "MV/SLOP.STR":       # length, first words, data, checksums
        return [range(o + a, o + b) for n in LOGO for o in mdec.Movie(old).sectors[n] for a, b in ((20, 24), (28, 36), (40, 2336))]
    m = subs.MODULES[name[:-2]]
    out = [range(a - build.disc.OVERLAY, a - build.disc.OVERLAY + 4) for a in m["hooks"]] + [range(len(old), len(new))]
    if name == "ENDI.B":
        line = subs.CARD_LINE - build.disc.OVERLAY
        out += [range(line, line + 8), range(script.TABLE, script.TABLE + 324), script.POOL]
    return out


def edc(data):
    crc = 0
    for byte in data:
        crc = crc >> 8 ^ EDC[(crc ^ byte) & 255]
    return crc


EDC = []
for n in range(256):
    for _ in range(8):
        n = n >> 1 ^ (0xD8018001 if n & 1 else 0)
    EDC.append(n)


@unittest.skipUnless(any((ROOT / "rom").glob("*(Track 01).bin")), "no dump in rom/")
class English(unittest.TestCase):
    """The translated disc, unpacked again and compared with the original's files."""

    def test_only_the_text_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            build.english(Path(tmp, "track01.bin"))
            dump = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso*"))
            subprocess.run([dump, "track01.bin", "-x", "files", "-s", "disc.xml"], cwd=tmp, check=True, capture_output=True)
            trees = [{p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file() and "DA" not in p.relative_to(root).parts}
                     for root in (build.disc.extract(), Path(tmp, "files"))]
            self.assertEqual(*map(sorted, trees))
            changed = set()
            for name, path in trees[0].items():
                old, new = path.read_bytes(), trees[1][name].read_bytes()
                if old != new:
                    changed.add(name)
                    self.assertEqual(romdiff.check(old, new, allowed(name, old, new), [])[0], [], name)
                    if name == "MV/SLOP.STR":       # mkpsxiso made new checksums for the changed sectors
                        for spots in (mdec.Movie(new).sectors[n] for n in LOGO):
                            for o in spots:
                                self.assertEqual(edc(new[o:o + 2056]), int.from_bytes(new[o + 2056:o + 2060], "little"), hex(o))
            self.assertEqual(changed, {*gfx.files(), "HIRO.B", "ENDI.B"})


if __name__ == "__main__":
    unittest.main()
