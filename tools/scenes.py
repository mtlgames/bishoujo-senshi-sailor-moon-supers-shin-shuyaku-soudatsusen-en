"""Reach the debug warp's scenes from a cold boot, with a savestate and a proof shot each (work/states/). Exit 1 lists every miss.

    python -X utf8 tools/scenes.py                       # all of tools/debug/scenes.tsv, on the build if there is one
    python -X utf8 tools/scenes.py 'talk_mo_.*' credits  # only the scenes whose whole name matches a pattern
    python -X utf8 tools/scenes.py --original ...        # on the original disc
    python -X utf8 tools/scenes.py --resume              # skip states newer than the disc image (after a killed run)

The skill's scene_states.py regen, plus --debugger: warp.lua needs exec hooks, and regen has no option for it.
"""
import re
import sys

from disc import ROOT
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import scene_states  # noqa: E402

BUILD = ROOT / "build/sailormoon_en.cue"
LIST = ROOT / "tools/debug/scenes.tsv"

if __name__ == "__main__":
    args = sys.argv[1:]
    if any(a.startswith("-") and a not in ("--original", "--resume") for a in args):
        sys.exit(__doc__)       # not a run of every scene over the states in work/states/
    options = [a for a in args if a == "--resume"]
    names = [a for a in args if not a.startswith("--")]
    rom = BUILD if BUILD.is_file() and "--original" not in args else next((ROOT / "rom").glob("*.cue"))
    scenes = LIST
    if names:
        rows = [r for r in LIST.read_text(encoding="utf-8").splitlines() if any(re.fullmatch(n, r.split("\t")[0]) for n in names)]
        if not rows:
            sys.exit(f"no scene matches {names}")
        scenes = ROOT / "work/qa/scenes_part.tsv"
        scenes.write_text("\n".join(rows) + "\n", encoding="utf-8")
    run = scene_states.emu_run
    scene_states.emu_run = lambda rom, out, *a: run(rom, out, "--debugger", *a)
    sys.exit(scene_states.main(["regen", str(scenes), "--rom", str(rom), "--warp", str(ROOT / "tools/debug/warp.lua"),
                                "--out", str(ROOT / "work/states"), "--jobs", "6", "--frames", "9000", "--var", "TRACE=1", *options]))
