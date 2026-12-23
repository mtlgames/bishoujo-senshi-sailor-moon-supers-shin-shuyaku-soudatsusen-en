"""review.py: independent read-only reviews of the English by the review agent (docs/decisions.md D8), four at a time.

    python -X utf8 tools/review.py batch b001 ..    # work/review/bNNN.txt (batches.py pairs) -> work/review/bNNN.md
    python -X utf8 tools/review.py story [NAME ..]  # work/qa/story/chapters/NAME.txt -> work/review/NAME.md (default: all)"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-opus-5-6:high"
CHAPTERS = ROOT / "work/qa/story/chapters"
NOTE = """
## This project
Game: Bishoujo Senshi Sailor Moon SuperS: Shin Shuyaku Soudatsusen (PlayStation). Target language: English.
Nearly all lines are subtitles for speech. The Japanese of voice rows (ids like 091_0_04) was transcribed by speech
recognition: where the transcript itself looks misheard, say so as Minor and give the likely Japanese.
Row ids: 09x/10x = before a fight, the hero speaks, the next row is the opponent's answer; 11x = the hero after beating that
opponent (the loser says nothing); 07 won, 08 lost, 05 continue. Lines of different fights are separate scenes.
Space: a line before a fight holds about 130 characters, after a fight 5 lines of about 28, a victory-movie line about 90 in all,
a report-card comment has exactly 3 lines of at most about 40 characters (`[n]` = break). Suggested English must fit.
Everything you need is below; you may also Read files in the repo.
"""


def review(job):
    brief, source, name = job
    parts = [(Path(SCRIPTS).parent / f"assets/{brief}-brief.md").read_text(encoding="utf-8"), NOTE]
    for path in (ROOT / "glossary.md", ROOT / "docs/style-reference.md", ROOT / "docs/synopsis.md", source):
        parts.append(f"\n===== {path.relative_to(ROOT).as_posix()}\n{path.read_text(encoding='utf-8')}")
    out = ROOT / f"work/review/{name}.md"
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/review_agent.py", AGENT, "--out", out], cwd=ROOT,
                       input="\n".join(parts), encoding="utf-8", capture_output=True)
    print(f"{name}: {'ok' if not r.returncode else r.stderr[-500:]}", flush=True)
    return r.returncode


if __name__ == "__main__":
    kind, names = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if kind == "batch" and names:
        jobs = [("reviewer", ROOT / f"work/review/{n}.txt", n) for n in names]
    elif kind == "story":
        jobs = [("story-reviewer", CHAPTERS / f"{n}.txt", n) for n in names or sorted(p.stem for p in CHAPTERS.glob("*.txt"))]
    else:
        sys.exit(__doc__)
    with ThreadPoolExecutor(4) as pool:
        sys.exit(max(pool.map(review, jobs)))
