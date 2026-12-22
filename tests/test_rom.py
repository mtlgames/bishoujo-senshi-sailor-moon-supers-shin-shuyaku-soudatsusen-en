"""check_rom.check() accepts the listed dump and refuses a wrong or missing one (temp files, no disc needed)."""
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import check_rom


class CheckRom(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dump = Path(tmp.name, "a 'b' c.bin")
        self.listing = Path(tmp.name, "rom.sha1")
        self.dump.write_bytes(b"good")
        # an absolute path on the right of ROOT / name wins, so the temp file is what gets checked
        self.listing.write_text(f"# comment\n{hashlib.sha1(b'good').hexdigest()}  {self.dump}{os.linesep}", encoding="utf-8")

    def test_good(self):
        check_rom.check(self.listing)

    def test_wrong(self):
        self.dump.write_bytes(b"bad")
        with self.assertRaises(SystemExit):
            check_rom.check(self.listing)

    def test_missing(self):
        self.dump.unlink()
        with self.assertRaises(SystemExit):
            check_rom.check(self.listing)


if __name__ == "__main__":
    unittest.main()
