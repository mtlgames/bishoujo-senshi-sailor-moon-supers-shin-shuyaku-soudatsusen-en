"""The redrawn graphics (tools/gfx.py) and the movie frame codec they use (tools/mdec.py)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches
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

    def test_every_menu_letter_has_its_own_place(self):
        """The original shows the same three letters in VERSUS and PRACTICE. Each of the 20 models must show its own picture."""
        files, places = gfx.files(), set()
        for k, tim in enumerate(list(disc.tims(files["DM/TI/TS.M"]))[:20]):
            x, y = tim[2:4]
            places.add((x, y))
            for face in range(4):
                o = k * 0xD0 + 0x2C + face * 0x20
                model = files["DM/TI/TS.D"][o:o + 16]
                self.assertEqual(model[6], x // 64 + y // 256 * 16, k)
                self.assertEqual({(u // 32 * 8, v // 32 * 32) for u, v in zip(model[::4], model[1::4])}, {(x % 64, y % 256)}, k)
        self.assertEqual(len(places), 20)

    def cleared(self, name):
        """The file's pictures with the new lettering switched off."""
        f = gfx.File(name)
        with mock.patch.object(gfx, "put"):
            gfx.GROUPS[name](f, gfx.words())
        return f.pictures

    def left(self, p, ink):
        """[(x, y)] of old ink that is still there and touches, through ink, a pixel that was cleared."""
        gone = ink & (p.px != p.old)
        self.assertTrue(gone.any())
        seen = gone
        while True:
            more = gfx.grow(seen, 1, True)[1:-1, 1:-1] & ink
            if (more == seen).all():
                return [(int(x), int(y)) for y, x in zip(*np.nonzero(seen & ~gone))]
            seen = more

    def test_title_statue_is_whole(self):
        """In all six titles the winged horse is grey wherever it stands: no planet and no sky fills it."""
        for name in gfx.PLANETS:
            horse = gfx.horse()[:118]
            colour = np.ptp(gfx.aligned(name, gfx.background(name)), -1)[horse]
            self.assertLess((colour > 56).mean(), 0.04, name)

    def test_movie_sky_stays_dark_under_the_logo(self):
        """Frames where the logo rests: between the word and the moon there is black sky, no moon colour."""
        movie = mdec.Movie(bytearray(gfx.files()["MV/SLOP.STR"]))
        for number in (392, 395, 398, 401):
            self.assertLess(movie.frame(number).pixels()[115:119, 60:165].max(-1).mean(), 40, number)

    def test_no_old_ink_on_the_plates(self):
        """The rest of the title logos and the movie (photos, no ink colours) is not covered: look at tools/gfx.py's pictures."""
        frame = {("DM/SLS.M", 4): [(3, 3), (4, 3), (5, 3), (3, 4), (3, 5)]}     # the shadow in its corner, touched by the word's
        for name, inks in {"DM/OP.M": {0: (0xA, 0xD, 0xE, 1, 5, 8), 1: (6, 0xE)},
                           "DM/SLS.M": {2: (0xD7, 0xF3, 0xFF), 3: (7, 0xC, 0xE), 4: (7, 0xC, 0xE)},
                           "DM/SLV.M": {0: (4, 2)}, "DM/ED.M": {0: (4, 2)}}.items():
            pictures = self.cleared(name)
            for i, ink in inks.items():
                p = pictures[i]
                self.assertEqual(self.left(p, np.isin(p.old, ink)), frame.get((name, i), []), (name, i))

    def test_no_old_ink_on_the_help_screen(self):
        for p in self.cleared("DM/OP.M")[3:]:
            dark = p.rgb(p.old).astype(int).sum(-1) < 200
            dark[124:] = False
            self.assertEqual(self.left(p, dark), [])        # brown and blue letters on the plates
            self.assertFalse((p.rgb()[148:, :, 0] > 60).any())      # yellow ones on the green pattern

    def test_no_old_ink_on_flat_pictures(self):
        for name, numbers in (("DM/TI/TS.M", range(20)), ("DM/SLS.M", (0, 1)), ("DM/STF.M", range(14))):
            pictures = self.cleared(name)
            for i in numbers:
                self.assertEqual(np.ptp(pictures[i].px), 0, (name, i))
        self.assertFalse(self.cleared("DM/OP.M")[2].px[16:].any())
        for name in ("SC/AR.H", "SC/LN.H", "SC/TK.H"):
            self.assertFalse(self.cleared(name)[0].px[160:].any(), name)

    def test_no_old_ink_in_the_move_lists(self):
        """All ten share one frame, whatever the words were; only arrows differ from it, and an arrow is over 100 pixels."""
        lists = {n: self.cleared(f"SC/{n}.T")[0] for n in gfx.MOVES}
        bare = lists["PNE"].px.copy()
        bare[44:190, 12:224] = 255      # where Neptune's arrows are
        banner = np.zeros(bare.shape, bool)
        banner[3:21, 74:186] = True     # a flat colour a row, not the same in every list
        for name, p in lists.items():
            rgb = p.rgb().astype(int)
            self.assertFalse((banner & (np.ptp(rgb, -1) < 40)).any(), name)     # black, white and grey were the letters
            todo = (p.px != bare) & ~banner
            while todo.any():
                seen = np.zeros_like(todo)
                seen[tuple(np.argwhere(todo)[0])] = True
                size = 0
                while seen.sum() > size:
                    size = seen.sum()
                    seen = gfx.grow(seen, 1, True)[1:-1, 1:-1] & todo
                self.assertGreater(size, 100, (name, np.argwhere(seen)[0].tolist()))
                todo &= ~seen


class Gate(unittest.TestCase):
    def test_lint_wants_every_graphics_row(self):
        rows = script.read("graphics.tsv")
        self.assertTrue(all(batches.needs_english(r | {"en": ""}) for r in rows))
        self.assertFalse(any(batches.needs_english(r) for r in rows))


if __name__ == "__main__":
    unittest.main()
