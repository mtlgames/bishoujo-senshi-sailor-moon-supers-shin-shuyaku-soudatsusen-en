"""icons.py: the speakers' face icons out of the scrolling movies -> gfx/icons.png, 24x24 tiles: a column a speaker
(SPEAKERS), upper row for the left side of the screen, lower row for the right (the game mirrors the face).

    python -X utf8 tools/icons.py        # needs ffmpeg; run once, the PNG is in git

The movies draw them into the video, so each icon is the median of the frames it scrolls through. The last column says
"all" in Japanese there (全員): the build draws it in English instead (subs.py)."""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import disc
import script

SPEAKERS = ("Sailor Moon", "Sailor Mercury", "Sailor Mars", "Sailor Jupiter", "Sailor Venus", "Sailor Chibi Moon",
            "Sailor Pluto", "Sailor Neptune", "Sailor Uranus", "Sailor Saturn", "Everyone")
HERO = {"OPHI": "Sailor Moon", "MO": "Sailor Moon", "MC": "Sailor Mercury", "MR": "Sailor Mars", "JP": "Sailor Jupiter",
        "VI": "Sailor Venus", "CH": "Sailor Chibi Moon"}
SPEED = {m: 19 / 15 if m == "OPHI" else 28 / 15 for m in HERO}      # pixels a frame, measured
SIZE, W, H = 24, 304, 224
ICON_X = (22, 258)
PNG = disc.ROOT / "gfx/icons.png"


def side(movie, speaker):
    """0 = icon on the left (the movie's heroine), 1 = on the right."""
    return int(speaker != HERO[movie])


def frames(movie):
    from skill import SCRIPTS       # here: the build imports this module, and a clone without the skill must build
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp, "m.str")
        subprocess.run([sys.executable, Path(SCRIPTS, "str2352.py"), disc.FILES / f"MV/{movie}.STR", out], check=True, capture_output=True)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-map", "0:v", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def tracked(movie):
    """For each side the icons in the order they come up, each a list of crops."""
    v, out = frames(movie), ([], [])
    for s, x in enumerate(ICON_X):
        found = []
        for f in range(8, len(v)):
            rows = (np.abs(v[f, :, x:x + SIZE].astype(int) - v[3, :, x:x + SIZE]).max(axis=2) > 24).sum(axis=1) >= SIZE - 5
            edge = np.flatnonzero(np.diff(np.concatenate([[0], rows, [0]])))
            found += [(a + f * SPEED[movie], v[f, a:a + SIZE, x:x + SIZE]) for a, b in zip(edge[::2], edge[1::2])
                      if SIZE - 2 <= b - a <= SIZE + 1 and a + SIZE <= H]
        last = -99
        for at, crop in sorted(found, key=lambda t: t[0]):
            if at - last > 8:
                out[s].append([])
            out[s][-1].append(crop)
            last = at
    return out


def main():
    disc.extract()
    sheet = np.zeros((SIZE * 2, SIZE * len(SPEAKERS), 3), np.uint8)
    tiles = {}
    with ThreadPoolExecutor(4) as pool:
        for movie, sides in zip(HERO, pool.map(tracked, HERO)):
            for s, seen in enumerate(sides):
                names = [r["speaker"] for r in script.read("movies.tsv") if r["id"].rsplit("_", 1)[0] == movie and side(movie, r["speaker"]) == s]
                if len(seen) != len(names):
                    sys.exit(f"{movie}: {len(seen)} icons on side {s} for {len(names)} lines")
                for name, crops in zip(names, seen):
                    tiles.setdefault((s, SPEAKERS.index(name)), []).extend(crops)
    for (s, i), crops in tiles.items():
        sheet[s * SIZE:(s + 1) * SIZE, i * SIZE:(i + 1) * SIZE] = np.median(np.stack(crops), axis=0)
    PNG.parent.mkdir(exist_ok=True)
    Image.fromarray(sheet).save(PNG)


if __name__ == "__main__":
    main()
