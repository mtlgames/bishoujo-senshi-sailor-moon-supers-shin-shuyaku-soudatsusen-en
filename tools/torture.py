"""torture.py: a build whose boxes hold every glyph and lines of exactly the box's width, and a shot of each box.

    python -X utf8 tools/torture.py     # -> work/qa/shots/box_<group>.png, named in docs/boxes.tsv; then rebuild with build.py

Look at the shots after a change to the font, patch/subs.c or subs.BOXES. The normal build comes back at the end."""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import build
import subs
from disc import ROOT
from skill import SCRIPTS

GLYPHS = "!\"#$%&'()*+,-./ 0123456789 :;<=>?@  ABCDEFGHIJKLM NOPQRSTUVWXYZ [\\]^_`  abcdefghijklm nopqrstuvwxyz {|}~"
SHOTS = {       # group: row, scene, frame of the shot, and what to test: glyphs or full lines
    "talk": ("091_0_04", "talk_mo_mc", 1120, "glyphs"), "win": ("111_0_03", "win_mo_mc", 1150, "full"),
    "win2": ("08_0_03", "win_mo_mc", 1420, "full"), "lose2": ("07_1_07", "lose_mo_ch", 1170, "full"),
    "lose": ("08_0_02", "lose_mo_ch", 1300, "full"), "draw": ("08_1_02", "draw_mo_ch", 1070, "full"),
    "draw2": ("08_1_07", "draw_mo_ch", 1280, "full"),
    "continue": ("05_6_02", "continue", 1800, "full"), "gameover": ("05_0_13", "lose_mo_ch", 2720, "full"),
    "movie": ("WMO", "victory_mo", 3250, "full"), "scroll": ("OPHI_01", "story_intro", 1250, "glyphs"),
    "card": ("card_luna_1", "cards_luna", 1590, "full"),
}


def exact(w):
    """A line exactly w pixels wide."""
    line = "WMQ@" * 40
    while subs.width(line) > w:
        line = line[:-1]
    for narrow in ("m", "e", "f", "i", "l"):        # 10, 7, 4, 3, 3 pixels
        while subs.width(line + narrow) <= w:
            line += narrow
    return line


def fill(group, kind):
    _, _, w, lines, _ = subs.BOXES[group]
    if kind == "glyphs":
        return GLYPHS
    return "[n]".join(f"{i}{exact(w - subs.width(str(i)))}" for i in range(1, lines + 1))


def shoot(item):
    group, (_, scene, frame, _) = item
    out = ROOT / f"work/qa/torture/{group}"
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", build.OUT.with_suffix(".cue"), "--out", out, "--debugger",
                        "--script", ROOT / "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--var", "STAY=1", "--frames", str(frame)],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        (ROOT / "work/qa/shots").mkdir(parents=True, exist_ok=True)
        shutil.copy(out / "final.png", ROOT / f"work/qa/shots/box_{group}.png")
    return f"{group}: exit {r.returncode}", r.returncode


if __name__ == "__main__":
    qa = [a for g, (row, _, _, kind) in SHOTS.items() for a in ("--qa", f"{row}={fill(g, kind)}")]
    subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/build.py", *qa], check=True)
    with ThreadPoolExecutor(6) as pool:
        done = list(pool.map(shoot, SHOTS.items()))
    print("\n".join(text for text, _ in done))
    subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/build.py"], check=True)
    sys.exit(any(code for _, code in done))
