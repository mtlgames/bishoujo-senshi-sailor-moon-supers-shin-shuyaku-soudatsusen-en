"""Phase 4: script/ against the original disc: roundtrip, and nothing left out. Skipped where the dump isn't there."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc
import script

SJIS = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){3,}|(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){5,}(?=\0)")
DIGITS = range(0xE00, 0xE18)    # ENDI.B: full-width 9876543210, the only string that is not script
KANA = re.compile(r"[ぁ-んァ-ヶ]")


class Files(unittest.TestCase):
    def test_rows(self):
        ids = []
        for path in script.SCRIPT.glob("*.tsv"):
            for r in script.read(path.name):
                ids.append(r["id"])
                self.assertEqual(list(r), script.COLUMNS, path.name)
                self.assertTrue(r["jp"] and r["box"] and (r["speaker"] or r["box"] == "gfx"), r["id"])
                self.assertRegex(r["jp"].replace("[n]", ""), r"^[^\[\]]+$", r["id"])
        self.assertEqual(len(ids), len(set(ids)))


@unittest.skipUnless(disc.FILES.is_dir() or any((ROOT / "rom").glob("*(Track 01).bin")), "no dump in rom/")
class Original(unittest.TestCase):
    def test_card_roundtrip(self):
        endi = disc.read("ENDI.B")
        jp = [r["jp"] for r in script.read("card.tsv")]
        self.assertEqual(jp, script.decode_card(endi))
        blank = bytearray(endi)
        blank[script.POOL.start:script.POOL.stop] = b"\xAA" * len(script.POOL)
        self.assertEqual(script.encode_card(blank, jp), endi)     # every byte of the pool comes from a row

    def test_card_refuses_long_lines(self):
        with self.assertRaisesRegex(ValueError, "over 16"):
            script.encode_card(disc.read("ENDI.B"), ["あ" * 17 + "[n]い[n]う"] * 27)

    def test_no_other_strings_in_code(self):
        root = disc.extract()
        for path in [*root.glob("*.B"), root / "SLPS_002.60"]:
            for m in SJIS.finditer(path.read_bytes()):
                known = path.name == "ENDI.B" and (m.start() in script.POOL or m.start() in DIGITS)
                self.assertTrue(known, f"{path.name} {m.start():#x}: {m[0][:24].decode('cp932', 'replace')}")

    def test_every_spoken_line_has_a_row(self):
        have = {r["id"] for r in script.read("voice.tsv")}
        want = set()
        for path in sorted((disc.extract() / "SN").glob("*.M")):
            d = path.read_bytes()
            spoken = disc.spoken(d)
            want |= {f"{path.stem}_{group}_{number:02}" for group, number in spoken}
            # the last sample is the sound effect; every other one is in a spoken line
            used = {v for notes in disc.lines(d).values() for _, v in notes}
            self.assertEqual(used, set(range(1, len(disc.vab(d)) + 1)), path.name)
        movies = {p.stem for p in (disc.extract() / "MV").glob("W*.STR")}
        self.assertEqual(have, want | movies)

    def test_every_dialogue_movie_has_rows(self):
        have = {r["id"].split("_")[0] for r in script.read("movies.tsv")}
        movies = {p.stem for p in (disc.extract() / "MV").glob("*.STR")}
        self.assertEqual(have, {m for m in movies if not m.startswith("W") and m != "SLOP"})


if __name__ == "__main__":
    unittest.main()
