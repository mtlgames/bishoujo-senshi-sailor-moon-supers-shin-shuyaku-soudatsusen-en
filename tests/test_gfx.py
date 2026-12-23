"""The redrawn graphics (tools/gfx.py) and the movie frame codec they use (tools/mdec.py)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc
import gfx
import mdec
import script


@unittest.skipUnless(any((ROOT / "rom").glob("*(Track 01).bin")), "needs the dump in rom/")
class Graphics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disc.extract()

    def test_movie_round_trip(self):
        """Frames of the opening movie decode and encode to the same bytes, headers included."""
        original = disc.read("MV/SLOP.STR")
        movie = mdec.Movie(bytearray(original))
        for number in (1, 2, 354, 370, 401, 900, 1300):
            self.assertTrue(movie.store(number, movie.frame(number).encode()), number)
        self.assertEqual(bytes(movie.data), original)

    def test_every_file_is_redrawn_in_place(self):
        """Each file changes and keeps its size, and every row of graphics.tsv has its English."""
        for name, data in gfx.files().items():
            self.assertEqual(len(data), len(disc.read(name)), name)
            self.assertNotEqual(data, disc.read(name), name)
        self.assertEqual([r["id"] for r in script.read("graphics.tsv") if not r["en"]], [])


if __name__ == "__main__":
    unittest.main()
