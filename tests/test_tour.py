"""tools/tour.py reads what the engine drew from a run's log; this feeds it made-up logs."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc
import subs
import tour


@unittest.skipUnless(disc.FILES.is_dir() or any((ROOT / "rom").glob("*(Track 01).bin")), "no dump in rom/")
class Drawn(unittest.TestCase):
    def log(self, name, group, lines=None):
        text = subs.balanced(tour.texts()[name]["en"], subs.BOXES[group][2])
        return "\n".join([f"LINE {name} frame 9", *(f"DRAW {t}" for t in text[:lines])]) + "\n"

    def test_a_line_counts_only_when_drawn_whole(self):
        name = next(i for i, r in tour.texts().items() if tour.subs.groups(r) == ["talk"] and len(subs.wrap(r["en"], subs.BOXES["talk"][2])) == 2)
        self.assertEqual(tour.drawn(self.log(name, "talk")), ({name}, []))
        self.assertEqual(tour.drawn(self.log(name, "talk") + "DRAW a report-card line\n"), ({name}, []))
        seen, bad = tour.drawn(self.log(name, "talk", 1))
        self.assertFalse(seen)
        self.assertEqual(len(bad), 1)

    def test_menu_calls_are_no_texts(self):
        self.assertEqual(tour.drawn("LINE 03_1_05 frame 1\n"), (set(), []))

    def test_every_voice_line_has_a_scene(self):
        self.assertEqual(len([n for n in tour.SCENES if n.startswith("talk_")]), 54)
        self.assertEqual({v[2]["VARIANT"] for n, v in tour.SCENES.items() if n.startswith("lose_")}, {0, 1})


if __name__ == "__main__":
    unittest.main()
