"""The facts marked T in docs/re/, against the original disc. Skipped where the dump isn't there (a fresh clone)."""
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc


class Lzss(unittest.TestCase):
    def test_literals_and_overlapping_copy(self):
        # flags 0b11: two literals, then a copy of 5 from ring 0xFEE (overlaps itself)
        self.assertEqual(disc.unlzss(b"\x03AB\xEE\xF2", limit=7), b"ABABABA")


@unittest.skipUnless(disc.FILES.is_dir() or any((ROOT / "rom").glob("*(Track 01).bin")), "no dump in rom/")
class Disc(unittest.TestCase):
    def test_report_card(self):
        lines = [line for speaker in disc.comments() for comment in speaker for line in comment]
        self.assertEqual({len(line) for line in lines}, {16})
        self.assertEqual(len(set(lines)), 81)
        self.assertEqual(disc.comments()[0][8][2].rstrip("\u3000"), "さらばだ。")
        self.assertEqual(disc.comments()[1][4][2].rstrip("\u3000"), "ファイト！")

    def test_overlay_table(self):
        exe = disc.read("SLPS_002.60")[0x800:]
        names = []
        for i in range(11):
            name, entry = struct.unpack_from("<2I", exe, 0x3C58C - 0x10000 + 8 * i)
            names.append(exe[name - 0x80010000:].split(b".", 1)[0].decode())
            self.assertGreaterEqual(entry, disc.OVERLAY)
        self.assertEqual(names, ["\\" + n for n in "GAME TITLE SOUND LOAD TITL HIRO VS2P VSCO TRAN OPTI ENDI".split()])

    def test_voice_banks(self):
        banks = sorted((disc.extract() / "SN").glob("*.M"))
        self.assertEqual(len(banks), 25)
        for p in banks:
            for i, (_, a) in enumerate(disc.vab(p.read_bytes()), 1):
                self.assertTrue(a[:16] == bytes(16) != a[16:32], f"{p.name} sample {i}")

    def test_portraits(self):
        used = 0
        for p in sorted((disc.extract() / "DM/SF").rglob("*.[EVS]")):
            for k, tim in disc.faces(p.read_bytes()):
                used += 1
                _, bpp, _, _, w, h, *_ = next(disc.tims(tim))
                self.assertEqual((bpp, w, h), (8, 128, 160), f"{p.name} slot {k}")
        self.assertEqual(used, 542)

    def test_survey_offsets(self):
        """Every `DM/x.M` 0xNNN in the graphics survey's first column is a real TIM."""
        rows = [r.split("|")[2] for r in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines() if re.match(r"\| G\d", r)]
        seen = 0
        for cell in rows:
            m = re.search(r"`(DM/\S+)`", cell)
            if m:
                have = {t[0] for t in disc.tims(disc.read(m[1]))}
                for off in re.findall(r"0x[0-9a-f]+", cell):
                    self.assertIn(int(off, 16), have, cell)
                    seen += 1
        self.assertGreater(seen, 15)


if __name__ == "__main__":
    unittest.main()
