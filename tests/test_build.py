"""Identity: the unpacked disc, packed again with no edits, is the original data track. Skipped without the dump."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build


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


if __name__ == "__main__":
    unittest.main()
