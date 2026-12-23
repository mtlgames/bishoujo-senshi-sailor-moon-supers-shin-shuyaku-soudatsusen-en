"""subs.py: script/*.tsv -> HIRO.B and ENDI.B with the English text and its engine (patch/subs.c) behind them.

    python -X utf8 tools/subs.py check                       # fonts, boxes and widths of every text; the width gate (boxes.py)
    python -X utf8 tools/subs.py fit GROUP "some text"       # how a text wraps in a box (groups: BOXES)

A row with no English yet gets a marker: "[id] The quick brown fox..." filled up to its box."""
import re
import struct
import subprocess
import sys
from bisect import bisect
from functools import lru_cache

import disc
import icons
import script
from disc import ROOT

MODULES = {     # overlay: where the added code runs (the RAM behind the overlay, up to `end`, is unused: docs/re/subs.md)
    "HIRO": dict(base=0x80088800, end=0x800D9F00, bank=0x8006D778, state=0x8008867C, movie=0x80067720, tex=(384, 416),
                 hooks={0x8006685C: ("voice", 0x8001F20C), 0x8006CD54: ("draw", 0x80035FDC), 0x80067434: ("mv_next", 0x80025BA8),
                        0x800677D4: ("mv_in", 0x8003A484), 0x800671D4: ("mv_strip", 0x80037484), 0x80067ABC: ("mv_play", 0x80067720)}),
    "ENDI": dict(base=0x80071900, end=0x8013E500, bank=0x8006C0D4, state=0x800717A0, movie=0x80065A4C, tex=(384, 384),
                 hooks={0x8006636C: ("voice", 0x8001F20C), 0x8006BA18: ("draw", 0x80035FDC), 0x80065760: ("mv_next", 0x80025BA8),
                        0x80065B00: ("mv_in", 0x8003A484), 0x80065500: ("mv_strip", 0x80037484), 0x80065DE8: ("mv_play", 0x80065A4C)}),
}
# The overlay's table of sound banks: position -> file in SN/
BANKS = {"HIRO": ["02", "03", *(f"09{i}" for i in range(1, 7)), *(f"10{i}" for i in range(1, 7))],
         "ENDI": [*(f"11{i}" for i in range(1, 7)), "07", "08", "05"]}
CARD_LINE = 0x80067998          # ENDI's draw_line(string, x, y)
# group: x, y, width in pixels, lines, 1 = a short text sits at the bottom. The scroll and the card have their own layout.
# After a fight 1P is on the left and the winner higher up; win2, lose2, draw2 = 2P's line, on her side of the screen.
BOXES = {"talk": (8, 188, 304, 3, 1), "win": (6, 167, 172, 5, 0), "win2": (142, 14, 172, 5, 0),
         "lose": (6, 14, 172, 5, 0), "lose2": (142, 167, 172, 5, 0), "draw": (6, 12, 172, 2, 0), "draw2": (142, 12, 172, 2, 0),
         "continue": (8, 12, 304, 2, 0), "gameover": (8, 180, 304, 2, 1), "movie": (6, 190, 292, 2, 1),
         "scroll": (0, 0, 206, 6, 0), "card": (0, 0, 254, 3, 0)}
PITCH, GAP = 13, 12            # scroll: a line, and the space between two speakers
TEXT_X = (50, 50)               # scroll: text starts here, icon on the left / on the right
SPOKEN = {"WMO": (45, 158), "WCH": (42, 150), "WVI": (53, 165), "WMR": (45, 140), "WJP": (45, 145), "WMC": (55, 145)}    # movie frames
FILLER = "The quick brown fox jumps over the lazy dog. "
GCC = ROOT / "tools/gcc-mips/bin"


@lru_cache(None)
def font():
    """Helvetica Bold 12: for each character 32..126 its advance and 14 rows of bits (bit 15 = one pixel left of the pen)."""
    out, code = {}, None
    lines = iter((ROOT / "fonts/helvB12.bdf").read_text(encoding="latin-1").splitlines())
    for line in lines:
        key, *arg = line.split()  or [""]
        if key == "ENCODING":
            code = int(arg[0])
        elif key == "DWIDTH":
            advance = int(arg[0])
        elif key == "BBX":
            w, h, x, y = map(int, arg)
        elif key == "BITMAP" and 32 <= code < 127:
            rows, top = [0] * 14, 11 - h - y        # baseline under row 10
            for i in range(h):
                bits = next(lines)
                rows[top + i] = int(bits, 16) << 16 - 4 * len(bits) >> x + 1        # x = -1 for j
            out[code] = advance + (code == ord("r")), rows     # else r touches the next letter: "turn" reads as "tum"
    return [out[c] for c in range(32, 127)]


def width(text):
    bad = sorted({c for c in text if not " " <= c <= "~"})
    if bad:
        raise ValueError(f"no such character in the font: {''.join(bad)}")
    return sum(font()[ord(c) - 32][0] for c in text)


def wrap(text, w):
    """Greedy, at spaces; `[n]` = a break. A sentence's first word, "I" and "a" don't stay behind at the end of a line.
    fit() in subs.c does the same at run time."""
    out = []
    for part in text.split("[n]"):
        line = ""
        for word in part.split(" "):
            longer = f"{line} {word}" if line else word
            while line and width(longer) > w:
                head, _, last = line.rpartition(" ")
                if head and (head[-1] in ".!?" or len(last) == 1):
                    out.append(head)
                    line, longer = last, f"{last} {word}"
                else:
                    out.append(line)
                    line, longer = "", word
            line = longer
        out.append(line)
    return out


def narrow(text, w):
    """The narrowest width that needs no more lines than w. narrow() in subs.c does the same at run time."""
    lines = len(wrap(text, w))
    while w > 8 and len(wrap(text, w - 4)) == lines:
        w -= 4
    return w


def balanced(text, w):
    """The lines as they are drawn: about the same length, no lone word in the last one."""
    return wrap(text, narrow(text, w))


def problems(text, group):
    _, _, w, most, _ = BOXES[group]
    lines = wrap(text, w)
    return [f"{len(lines)} lines, {most} fit"] * (len(lines) > most) + [f"{width(x)} px, {w} fit: {x}" for x in lines if width(x) > w]


def groups(row):
    """The boxes a script row is drawn in. Bank 07: 2P has won; bank 08: 2P has lost, 1P has lost (group 0), a draw (group 1)."""
    bank = row["id"].split("_")[0]
    if row["box"] in ("card", "scroll", "movie"):
        return [row["box"]]
    if row["box"] == "continue":        # "play again" is heard as GAME OVER comes up
        return ["gameover" if row["id"].endswith("_13") else "continue"]
    if row["box"] == "talk":
        return ["win"] if bank[:2] == "11" else ["talk"]
    return {"07": ["lose2"], "08": ["win2", "lose", "draw", "draw2"]}[bank] if row["box"] == "result" else []


def marker(row):
    """The row's id and a filler, as long as its tightest box takes."""
    name = f"[{row['id']}]"
    if row["box"] == "card":        # stored lines
        return "[n]".join(max((t for n in range(60) if width(t := f"{name}{i} {FILLER}"[:n].rstrip()) <= BOXES["card"][2]), key=len) for i in (1, 2, 3))
    text = f"{name} {FILLER * 8}"

    def over(n):        # a scroll takes the original's number of lines: the whole movie has to fit too
        part = text[:n].rstrip()
        return (any(problems(part, g) for g in groups(row))
                or row["box"] == "scroll" and len(wrap(part, BOXES["scroll"][2])) > row["jp"].count("[n]") + 1)
    return text[:bisect(range(len(text)), False, len(name), key=over) - 1].rstrip()


@lru_cache(None)
def rows():
    """Every row that is drawn, with its English or a marker."""
    out = []
    for name in ("card.tsv", "movies.tsv", "voice.tsv"):
        out += [r | {"en": r["en"] or marker(r)} for r in script.read(name) if groups(r)]
    return out


def lint(texts):
    bad = []
    for r in texts:
        if r["box"] == "card" and r["en"].count("[n]") != 2:
            bad.append(f"{r['id']}: a report card has 3 lines, use [n] twice")
        for g in groups(r):
            try:
                bad += [f"{r['id']} ({g}): {p}" for p in problems(r["en"], g)]
            except ValueError as e:
                bad.append(f"{r['id']}: {e}")
    for movie in icons.HERO:
        try:
            layout(movie, texts)
        except ValueError as e:
            bad.append(str(e))
    return bad


def layout(movie, texts):
    """The scroll: [(y, x, line)], [(y, x, icon number)], speed in 1/256 pixel a frame."""
    lines, faces, y = [], [], 0
    for r in (r for r in texts if r["id"].rsplit("_", 1)[0] == movie):
        side, text = icons.side(movie, r["speaker"]), balanced(r["en"], BOXES["scroll"][2])
        x = TEXT_X[0] if side == 0 else 252 - max(map(width, text))
        lines += [(y + 1 + i * PITCH, x, t) for i, t in enumerate(text)]
        faces.append((y, icons.ICON_X[side], side * len(icons.SPEAKERS) + icons.SPEAKERS.index(r["speaker"])))
        y += max(len(text) * PITCH, icons.SIZE) + GAP
    speed = (y + icons.H) / (movie_frames(movie) - 10)       # the last line leaves at the top as the movie ends
    if speed > icons.SPEED[movie] * 1.25:
        raise ValueError(f"{movie}: {y} pixels of text need {speed:.2f} pixels a frame, the original scrolls at {icons.SPEED[movie]:.2f}")
    return lines, faces, round(max(speed, icons.SPEED[movie] * 0.75) * 256)


@lru_cache(None)
def movie_frames(movie):
    """The frame number of the movie's last video sector (2336-byte sectors: 8 bytes of subheader, then the STR header)."""
    d = disc.read(f"MV/{movie}.STR")
    return max(struct.unpack_from("<I", d, o + 16)[0] for o in range(len(d) - 400 * 2336, len(d), 2336) if d[o + 8:o + 12] == b"\x60\x01\x01\x80")


def icon(n):
    """24x24 pixels, 3 bytes each: a face from the original movie in a clean frame; the last one says ALL."""
    from PIL import Image, ImageDraw
    side, i = divmod(n, len(icons.SPEAKERS))
    size = icons.SIZE
    tile = Image.open(icons.PNG).convert("RGB").crop((i * size, side * size, (i + 1) * size, (side + 1) * size))
    draw = ImageDraw.Draw(tile)
    if icons.SPEAKERS[i] == "Everyone":
        draw.rectangle((0, 0, size, size), fill=(255, 176, 200))
        x = (size - width("ALL")) // 2
        for c in "ALL":
            advance, bits = font()[ord(c) - 32]
            for y, b in enumerate(bits):
                for k in range(16):
                    if b << k & 0x8000:
                        tile.putpixel((x + k - 1, y + 6), (170, 16, 40))
            x += advance
    draw.rectangle((0, 0, size - 1, size - 1), outline=(232, 224, 120))
    return tile.tobytes()


def c_text(s):
    return '"' + s.replace("[n]", "\n").replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def address(overlay, text):
    return disc.OVERLAY + disc.read(f"{overlay}.B").index(text.encode() + b"\0")


def data_h(name, texts):
    m = MODULES[name]
    order = [g for g in BOXES if g not in ("scroll", "card")]
    out = [f"#define {name}", f"#define BANK {m['bank']:#x}", f"#define GROUP {m['bank'] + 2:#x}", f"#define STATE {m['state']:#x}",
           f"#define TEXX {m['tex'][0]}", f"#define TEXY {m['tex'][1]}", "#define CLUTY 480", f"#define MOVIE {order.index('movie')}",
           f"#define MOVIE_MAIN ((void (*)(const char *)){m['movie']:#x})"]
    if name == "HIRO":
        out.append("#define BOX(state, l) 0")
    else:       # state 1 = the talk after a fight, 11 = GAME OVER; 0x8005E448 = who won, 0x80058CE4 = 1P's fighter
        box, bank = order.index, BANKS[name].index
        out.append(f"#define BOX(state, l) ((state) == 11 ? {box('gameover')} : (state) != 1 ? {box('continue')} : "
                   f"HALF(0x8005E448) == 1 ? ((l)->bank == {bank('08')} ? {box('win2')} : {box('win')}) : "
                   f"HALF(0x8005E448) == 2 ? ((l)->bank == {bank('07')} ? {box('lose2')} : {box('lose')}) : "
                   f"(l)->line - 2 == HALF(0x80058CE4) ? {box('draw')} : {box('draw2')})")
    out.append("static const struct box boxes[] = {" + ", ".join("{%d, %d, %d, %d, %d}" % BOXES[g] for g in order) + "};")
    out.append("static const u8 width[95] = {" + ", ".join(str(a) for a, _ in font()) + "};")
    out.append("static const u16 font[95][ROWS] = {" + ",\n".join("{" + ", ".join(map(hex, r)) + "}" for _, r in font()) + "};")
    # spoken lines
    seconds = {}
    out.append("static const struct line lines[] = {")
    for r in texts:
        bank, *rest = r["id"].split("_")
        if r["box"] in ("talk", "result", "continue") and bank in BANKS[name]:
            if bank not in seconds:
                seconds[bank] = disc.durations(bank)
            time = max(seconds[bank][r["id"]] + 0.4, len(r["en"]) / 18, 1)
            out.append(f"  {{{BANKS[name].index(bank)}, {int(rest[0])}, {int(rest[1])}, 0, {round(time * 60)}, 0, {c_text(r['en'])}}},")
    out.append("  {0, 0, 0, 0, 0, 0, 0}};")
    # movies
    used, table = [], []
    for movie in [*icons.HERO, *SPOKEN]:
        if f"\\MV\\{movie}.STR;1".encode() not in disc.read(f"{name}.B"):
            continue
        where = f"(const char *){address(name, chr(92) + f'MV{chr(92)}{movie}.STR;1'):#x}"
        if movie in SPOKEN:
            sub = next(r["en"] for r in texts if r["id"] == movie)
            table.append(f"  {{{where}, 0, 0, {c_text(sub)}, 0, 0, 0, {SPOKEN[movie][0]}, {SPOKEN[movie][1]}}},")
            continue
        lines, faces, speed = layout(movie, texts)
        for f in faces:
            if f[2] not in used:
                used.append(f[2])
        out.append(f"static const struct row rows_{movie}[] = {{" + ",\n".join(f"{{{y}, {x}, {c_text(t)}}}" for y, x, t in lines) + "};")
        out.append(f"static const struct face faces_{movie}[] = {{" + ", ".join(f"{{{y}, {x // 2}, {used.index(i)}}}" for y, x, i in faces) + "};")
        table.append(f"  {{{where}, rows_{movie}, faces_{movie}, 0, {len(lines)}, {len(faces)}, {speed}, 0, 0}},")
    out.append(f"static const u8 icons[{len(used)}][ICON * ICON * 3] = {{" + ",\n".join("{" + ",".join(map(str, icon(i))) + "}" for i in used) + "};")
    out.append("static const struct movie movies[] = {\n" + "\n".join(table) + "\n  {0}};")
    if name == "ENDI":
        out.append("const char *const card[81] = {" + ",\n".join(c_text(t) for r in texts if r["box"] == "card" for t in r["en"].split("[n]")) + "};")
    return "\n".join(out) + "\n"


def compile_module(name, texts):
    """(code and data at MODULES[name]['base'], {symbol: address})"""
    m, tmp = MODULES[name], ROOT / f"work/build/{name}"
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "data.h").write_text(data_h(name, texts), encoding="ascii")
    (tmp / "link.ld").write_text(f"SECTIONS {{ . = {m['base']:#x}; .all : {{ *(.text*) *(.rodata*) *(.data*) . = ALIGN(4); }} "
                                 f".bss : {{ *(.bss*) *(COMMON) }} end = .; /DISCARD/ : {{ *(.reginfo) *(.MIPS*) *(.comment) *(.pdr) *(.gnu*) }} }}\n", encoding="ascii")

    def run(tool, *args):
        r = subprocess.run([GCC / f"mipsel-none-elf-{tool}", *args], cwd=ROOT, capture_output=True, text=True)
        if r.returncode or r.stderr:
            sys.exit(f"{tool}: {r.stdout}{r.stderr}")
        return r.stdout
    elf = tmp / "subs.elf"
    run("gcc", "-march=r3000", "-mabi=32", "-msoft-float", "-EL", "-G0", "-mno-abicalls", "-fno-pic", "-O2", "-ffreestanding", "-fno-builtin",
        "-fno-tree-loop-distribute-patterns", "-fno-strict-aliasing", "-Wall", "-Wextra", "-Werror", "-nostdlib", f"-I{tmp}", "-T", tmp / "link.ld",
        "-e", str(m["base"]), "-Wl,--no-warn-rwx-segments", "patch/subs.c", "-o", elf)
    run("objcopy", "-O", "binary", "-j", ".all", elf, tmp / "subs.bin")
    symbols = {s[2]: int(s[0], 16) for s in (line.split() for line in run("nm", elf).splitlines()) if len(s) == 3}
    if symbols["end"] > m["end"]:
        sys.exit(f"{name}: the added code and buffers end at {symbols['end']:#x}, past the free RAM ({m['end']:#x})")
    return (tmp / "subs.bin").read_bytes(), symbols


def patch(name, texts):
    """The overlay file with the module behind it and the calls into it."""
    m, original = MODULES[name], disc.read(f"{name}.B")
    code, symbols = compile_module(name, texts)
    out = bytearray(original.ljust(m["base"] - disc.OVERLAY, b"\0") + code)

    def put(address, was, now):
        o = address - disc.OVERLAY
        if original[o:o + len(was)] != was:
            sys.exit(f"{name} {address:#x}: expected {was.hex()}, found {original[o:o + len(was)].hex()}")
        out[o:o + len(now)] = now
    jump = lambda op, to: struct.pack("<I", op << 26 | to >> 2 & 0x3FFFFFF)
    for address, (symbol, old) in m["hooks"].items():
        put(address, jump(3, old), jump(3, symbols[symbol]))
    if name == "ENDI":
        put(CARD_LINE, struct.pack("<2I", 0x27BDFDC8, disc_word(original, CARD_LINE + 4)), jump(2, symbols["card_line"]) + b"\0" * 4)
        table = disc.OVERLAY + script.TABLE
        first = symbols["card"] - m["base"]
        put(table, original[script.TABLE:script.TABLE + 324], code[first:first + 324])
        out[script.POOL.start:script.POOL.stop] = bytes(len(script.POOL))       # the Japanese lines: nothing points there now
    return bytes(out)


def disc_word(d, address):
    return struct.unpack_from("<I", d, address - disc.OVERLAY)[0]


def check():
    from skill import SCRIPTS
    texts = rows()
    bad = lint(texts)
    print("\n".join(bad) or f"{len(texts)} texts fit, {sum(r['en'].startswith('[') for r in texts)} of them markers")
    export = ROOT / "work/build/text.tsv"
    export.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{r['id']}{'#' + g if n else ''}\t{g}\t{r['jp']}\t{r['en']}".replace("[n]", "\\n") for r in texts for n, g in enumerate(groups(r))]
    export.write_text("\n".join(lines) + "\n", encoding="utf-8")
    gate = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/boxes.py", export, ROOT / "docs/boxes.tsv", "--root", ROOT])
    sys.exit(1 if bad else gate.returncode)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    elif len(sys.argv) == 4 and sys.argv[1] == "fit":
        for line in balanced(sys.argv[3], BOXES[sys.argv[2]][2]):
            print(f"{width(line):4} px  {line}")
        sys.exit("\n".join(problems(sys.argv[3], sys.argv[2])) or 0)
    else:
        sys.exit(re.sub(r"\n\nA row.*", "", __doc__, flags=re.S))
