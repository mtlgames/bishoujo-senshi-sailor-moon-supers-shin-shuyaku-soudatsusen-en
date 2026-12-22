"""The code facts tools/debug/warp.lua hooks and pokes (docs/re/debug.md), read from the original disc's code."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc
import mips


def at(module, address):
    base, code = mips.load(module)
    # from 5 instructions before, so a lui just above is known
    return next((text, ref) for a, text, ref, _ in mips.lines(base, code, address - 20, 6) if a == address)


@unittest.skipUnless(disc.FILES.is_dir() or any((ROOT / "rom").glob("*(Track 01).bin")), "no dump in rom/")
class Debug(unittest.TestCase):
    def test_globals(self):
        self.assertEqual(at("EXE", 0x80010FBC)[1], 0x8005CA4C)      # mode
        self.assertEqual(at("ENDI", 0x800686FC)[1], 0x8005E448)     # winner
        self.assertEqual(at("ENDI", 0x80068758)[1], 0x80058CE6)     # 2P fighter
        self.assertEqual(at("TITL", 0x80064C8C)[1], 0x80059E5C)     # champion

    def test_hooks(self):
        self.assertEqual(at("HIRO", 0x8006858C)[1], 0x80058CE6)     # stores the drawn opponent
        self.assertTrue(at("HIRO", 0x8006858C)[0].startswith("sh v0"))
        for call in (0x80010F84, 0x80010FF4, 0x80011010, 0x80011020):
            self.assertEqual(at("EXE", call)[1], 0x800112D4)        # run_overlay
        self.assertEqual(at("ENDI", 0x80064B34)[1], 0x800673DC)     # credits


if __name__ == "__main__":
    unittest.main()
