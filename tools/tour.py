"""tour.py: the phase 8 QA tour. Every scene of SCENES from its own cold boot, a contact sheet each, and proof that each English text was drawn.

    python -X utf8 tools/tour.py [--original] [--again] ['talk_mo_.*' ..]    # no name = all; --again = also what this build has done
    python -X utf8 tools/tour.py cover     # texts no scene drew (textcover.py); exit 1 if any
    python -X utf8 tools/tour.py init      # after a tour: its sheets into work/qa/manifest.tsv for the reviewers (qa_gate.py)
    python -X utf8 tools/tour.py gate      # phase 8's check: every sheet passed, every text drawn, labels centred, smoke

Sheets: work/qa/tour/<scene>/sheet.png (the original's: work/qa/tour_jp). Runs with their logs: work/qa/run, work/qa/run_jp.
A scene fails when the warp misses, when a voice line's text is not drawn in full as script/*.tsv has it, or when a line's shot is
missing. On the original only the pictures are taken. Scenes come from tools/debug/scenes.lua; tour.lua logs and shoots."""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import build
import script
import subs
from disc import ROOT
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool  # noqa: E402

QA = ROOT / "work/qa"
STRINGS, EXPORT = QA / "strings.tsv", QA / "text.tsv"      # id<TAB>number and id, en: for textcover.py and qa_gate.py
SCREEN = "0,0,320,240"
HEROES, ALL = ("mo", "mc", "mr", "jp", "vi", "ch"), ("mo", "mc", "mr", "jp", "vi", "ch", "pl", "np", "ur", "st")


def scenes():
    """{tour scene: (warp scene, frames, Lua variables, emu.py options, which shots, sheet.py options)}"""
    out = {}
    voice = ["l*.png"], ["--cols", "1", "--zoom", "2"]
    pages = ["--cols", "2", "--zoom", "2", "--max", "4"]
    at = lambda lo, hi, step: ["--shots", ",".join(map(str, range(lo, hi, step)))]
    warps = [line.split("\t")[0] for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    for s in warps:
        kind, *who = s.split("_")
        if kind == "talk":
            out[s] = s, 4000, {"STAY": 1, "QUIET": 500}, [], *voice
        elif kind == "win":         # the loser's two versions: every loser meets heroes of both parities
            out[s] = s, 4000, {"STAY": 1, "QUIET": 500, "VARIANT": sum(map(ALL.index, who)) % 2}, [], *voice
        elif kind in ("lose", "draw"):
            for v in (0, 1):
                out[f"{s}_{v}"] = s, 6000, {"STAY": 1, "QUIET": 1000, "VARIANT": v}, [], ["l*.png"], pages
        elif s == "continue_yes":
            out[s] = s, 6000, {"STAY": 1, "QUIET": 700}, [], ["l*.png"], pages
        elif kind == "ruins":
            out[s] = s, 4480, {"STAY": 1}, at(3100, 4400, 180), ["f0*.png"], pages
        elif kind == "victory":
            out[s] = s, 3980, {"STAY": 1}, at(3035, 3980, 135), ["f0*.png"], pages
        elif kind == "fight":
            out[s] = s, 4500, {"PLAY": 1, "AUTO": 3, "LATER": 9999}, ["--shot-every", "40"], ["f*.png"], ["--cols", "5", "--max", "20", "--div", "1", "--from", "1300"]
        elif kind in ("cards", "calls", "names", "auto") or s in ("credits", "options_buttons", "options_values"):
            skip = {"credits": "f*_216.png", "calls": "s*0[0-9]*.png", "cards": "card*.png", "names": "f*_a.png"}.get(kind, "f*_*[2-9]*.png")
            out[s] = s, 9000, {}, [], [skip], pages if kind in ("credits", "cards", "names", "auto") else ["--cols", "4", "--max", "16", "--div", "1"]
        elif kind == "demo":
            out[s] = s, 8500, {}, ["--shot-every", "150"], ["f*.png"], ["--cols", "5", "--max", "20", "--div", "1", "--from", "4850"]
        elif s == "story_intro":
            out[s] = s, 4660, {"STAY": 1}, at(700, 4660, 330), ["f*.png"], pages
        elif s == "opening_logo":
            out[s] = s, 6000, {"STAY": 1}, at(1800, 2300, 20), ["f*.png"], ["--cols", "4", "--max", "20", "--div", "1"]
            out["opening"] = s, 6000, {"STAY": 1}, ["--shot-every", "120"], ["f*.png"], ["--cols", "5", "--max", "20", "--div", "1"]
        else:
            out[s] = s, 9000, {}, [], ["final.png"], ["--zoom", "2"]
    return out


SCENES = scenes()
# labels in the middle of a plate: scene -> [(colour of the letters, tolerance, the plates' insides)], for inkbox.py
CENTRED = {
    "options": [("255,0,0", 60, "103,63,114,17"), ("128,0,0", 40, "103,111,114,17", "103,159,114,17")],
    "options_controls": [("255,0,0", 60, "111,19,107,17"), ("0,255,255", 90, "17,46,61,11"), ("0,128,128", 40, "17,207,123,11")],
    "story_ability": [("255,0,0", 60, "137,36,46,12", "137,51,46,11", "137,66,46,11", "137,80,46,11", "137,95,46,11", "137,109,46,11",
                       "137,124,46,11", "137,138,46,11"), ("0,255,255", 90, "133,159,53,11", "133,179,53,11")],
}


def texts():
    return {r["id"]: r for r in subs.rows()}


def write_tables():
    QA.mkdir(parents=True, exist_ok=True)
    rows = subs.rows()
    STRINGS.write_text("".join(f"{r['id']}\t{n:x}\n" for n, r in enumerate(rows, 1)), encoding="utf-8")
    EXPORT.write_text("id\ten\n" + "".join(f"{r['id']}\t{r['en']}\n" for r in rows), encoding="utf-8")


def drawn(log):
    """Which texts the run drew in full: ({id: ..}, problems). A voice line's DRAWs come right after its LINE."""
    rows, seen, bad = texts(), set(), []
    log = [line.split(" ", 1) for line in log.splitlines() if line.startswith(("LINE ", "DRAW "))]
    lines = [(i, rest.split(" ")[0]) for i, (kind, rest) in enumerate(log) if kind == "LINE"]
    for i, name in lines:
        if name not in rows:
            continue
        got = []
        for kind, rest in log[i + 1:]:
            if kind == "LINE":
                break
            got.append(rest)
        want = [subs.balanced(rows[name]["en"], subs.BOXES[g][2]) for g in subs.groups(rows[name])]
        if any(w == got[:len(w)] for w in want):        # the report card's lines may follow
            seen.add(name)
        else:
            bad.append(f"{name}: drew {got}")
    pieces = {rest for kind, rest in log if kind == "DRAW"}
    for name, r in rows.items():
        if r["box"] in ("card", "scroll", "movie") and set((subs.wrap if r["box"] == "card" else subs.balanced)(r["en"], subs.BOXES[r["box"]][2])) <= pieces:
            seen.add(name)
    return seen, bad


def run(name, original=False):
    warp, frames, lua, options, shots, sheet = SCENES[name]
    out, sheets = (QA / d / name for d in (("run_jp", "tour_jp") if original else ("run", "tour")))
    shutil.rmtree(out, ignore_errors=True)
    shutil.rmtree(sheets, ignore_errors=True)
    out.mkdir(parents=True)
    rom = next(build.ROM.glob("*.cue")) if original else build.OUT.with_suffix(".cue")
    lua = {"SCENE": f"'{warp}'", "TRACE": 1} | lua
    if not original:
        lua |= {f"TEXT_{m}": f"{v['base']:#x}" for m, v in subs.MODULES.items()}       # text() is the module's first function
    python = [sys.executable, "-X", "utf8"]
    code = run_cmd([*python, f"{SCRIPTS}/emu.py", str(rom), "--out", str(out), "--debugger", "--frames", str(frames),
                    "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/tour.lua"),
                    *(a for k, v in lua.items() for a in ("--var", f"{k}={v}")), *options], QA / f"{out.parent.name}_{name}.txt", 900)
    if code:
        return code
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace")
    pictures = sorted(p for g in shots for p in out.glob(g) if p.name[0] != "l" or p.stem[8:] in texts())   # not the menu calls, the countdown
    problems = [] if pictures else ["no shots"]
    if "STAY" not in lua and f"final frame {frames}" in log:
        problems.append("the warp missed")
    if not original:
        seen, bad = drawn(log)
        if shots != ["l*.png"]:     # the talk on the way to a movie or a menu has its own scenes
            seen = {i for i in seen if texts()[i]["box"] in ("card", "scroll", "movie")}
        numbers = {i: n for n, i in enumerate(texts(), 1)}
        with open(out / "log.txt", "a", encoding="utf-8") as f:
            f.writelines(f"TEXT {numbers[i]:x}\n" for i in sorted(seen))
        shutil.copy(STRINGS, out / "strings.tsv")
        shot = {p.stem[8:] for p in pictures}
        problems += bad + [f"{i}: drawn, no shot" for i in sorted(seen) if texts()[i]["box"] in ("talk", "result", "continue") and i not in shot]
    if problems:
        print(f"{name}: " + "; ".join(problems), flush=True)
        return 1
    sheets.mkdir(parents=True)
    crop = "0,0,640,240" if warp.startswith("title") else SCREEN
    return run_cmd([*python, f"{SCRIPTS}/sheet.py", *map(str, pictures), "--crop", crop, "--out", str(sheets / "sheet.png"), *sheet],
                   QA / f"{out.parent.name}_{name}_sheet.txt", 120)


def main(args):
    if any(a.startswith("-") and a not in ("--original", "--again") for a in args):
        sys.exit(__doc__)
    original, again = "--original" in args, "--again" in args
    names = [n for n in SCENES if any(re.fullmatch(p, n) for p in [a for a in args if not a.startswith("--")] or [".*"])]
    if not names:
        sys.exit("no such scene")
    write_tables()
    where = QA / ("run_jp" if original else "run")
    digest = "original" if original else hashlib.sha1(build.OUT.read_bytes()).hexdigest()
    result = run_pool(names, lambda n: run(n, original), workers=8, marker=lambda n: where / n / "done",
                      key=None if again else lambda n: f"{digest} {SCENES[n]}", cost=lambda n: SCENES[n][1])
    bad = {n: r for n, r in result.items() if r.startswith("FAIL")}
    print("\n".join(f"{n}: {r}" for n, r in bad.items()) or f"{len(result)} scenes toured")
    return 1 if bad else 0


def skill(name, *args):
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/{name}.py", *map(str, args)], cwd=ROOT).returncode


def cover():
    write_tables()
    return skill("textcover", QA / "run", STRINGS)


def init():
    """The sheets into the gate's manifest, with what a later text change makes stale (qa_gate.py scope)."""
    write_tables()
    return skill("qa_gate", "init", "work/qa/manifest.tsv", "work/qa/tour", "--build", "build/sailormoon_en.bin", "--text-src", "script/card.tsv",
                 "script/movies.tsv", "script/voice.tsv", "--export", "work/qa/text.tsv", "--cover", "work/qa/run", "--strings", "work/qa/strings.tsv",
                 "--ignore", "docs/*", "tests/*", "tools/tour.py", "tools/debug/*", "work/*", "*.md")


def gate():
    """Phase 8's check: all of it, so one run shows everything that is open."""
    missing = [n for n in SCENES if not (QA / "tour" / n / "sheet.png").is_file()]
    bad = [f"no sheet of {n}" for n in missing]
    for scene, labels in CENTRED.items():
        for ink, diff, *rects in labels:
            if skill("inkbox", QA / "run" / scene / "final.png", *rects, "--ink", ink, "--diff", diff):
                bad.append(f"{scene}: a label is off its plate's middle")
    for what, code in (("a text was never drawn", cover()),
                       ("a sheet has no passing verdict", skill("qa_gate", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md")),
                       ("smoke", skill("emu", "build/sailormoon_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"))):
        bad += [what] * (code != 0)
    print("\n".join(bad) or "phase 8 gate: all passed")
    return 1 if bad else 0


if __name__ == "__main__":
    command = {"cover": cover, "init": init, "gate": gate}.get(" ".join(sys.argv[1:]))
    sys.exit(command() if command else main(sys.argv[1:]))
