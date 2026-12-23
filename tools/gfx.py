"""gfx.py: the text drawn as graphics, redrawn in English over the original files (rows G1-G24 of docs/re/graphics.md).

    python -X utf8 tools/gfx.py OUTDIR      # before / after PNGs of every redrawn picture

The wording is in script/graphics.tsv. `files()` gives build.py the changed files; each keeps its size."""
import hashlib
import os
import pickle
import re
import struct
import sys
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import disc
import mdec
import script

FONTS = disc.ROOT / "fonts"


@lru_cache(None)
def words():
    return {r["id"]: r["en"] for r in script.read("graphics.tsv")}


# ---- pictures

class Picture:
    """An uncompressed picture inside a file: `px` holds palette numbers, `pal` the colours."""

    def __init__(self, data, start, w, h, bpp, clut):
        self.data, self.start, self.bpp = data, start, bpp
        raw = np.frombuffer(bytes(data[start:start + w * h * bpp // 8]), np.uint8)
        self.px = (raw if bpp == 8 else np.stack([raw & 15, raw >> 4], 1).reshape(-1)).reshape(h, w).copy()
        self.pal = np.array([[c << 3 & 0xF8, c >> 2 & 0xF8, c >> 7 & 0xF8] for c in clut], int)
        self.old = self.px.copy()

    def store(self):
        p = self.px.reshape(-1)
        raw = (p if self.bpp == 8 else p[::2] | p[1::2] << 4).astype(np.uint8).tobytes()
        self.data[self.start:self.start + len(raw)] = raw

    def rgb(self, px=None):
        return self.pal[self.px if px is None else px].astype(np.uint8)


class File:
    def __init__(self, name):
        self.name, self.original = name, disc.read(name)
        self.data, self.pictures = bytearray(self.original), []

    def tim(self, offset):
        t = next(t for t in disc.tims(self.original[offset:]) if t[0] == 0)
        return self.picture(offset + t[8] - len(t[7]), t[4], t[5], t[1], t[6])

    def picture(self, *where):
        self.pictures.append(Picture(self.data, *where))
        return self.pictures[-1]

    def bytes(self):
        for p in self.pictures:
            p.store()
        assert len(self.data) == len(self.original), self.name
        return bytes(self.data)


class Screen:
    """A 640x240 title: two 16-bit pictures side by side. `px` holds colours, three numbers a pixel."""
    HALVES = (0x214, 0, 384), (0x2D228, 384, 256)

    def __init__(self, data):
        self.data, self.start = data, 0x200
        raw = np.concatenate([np.frombuffer(bytes(data), "<u2", w * 240, o).reshape(240, w) for o, _, w in self.HALVES], 1).astype(int)
        self.px = np.stack([(raw >> s & 31) << 3 for s in (0, 5, 10)], -1)
        self.old = self.px.copy()

    def store(self):
        raw = (self.px >> 3 << (0, 5, 10)).sum(-1).astype("<u2")
        for o, x, w in self.HALVES:
            self.data[o:o + w * 480] = raw[:, x:x + w].tobytes()

    def rgb(self, px=None):
        return (self.px if px is None else px).astype(np.uint8)


# ---- lettering: boolean masks

@lru_cache(None)
def bdf(name):
    glyphs, code = {}, None
    lines = iter((FONTS / f"{name}.bdf").read_text(encoding="latin-1").splitlines())
    for line in lines:
        key, *arg = line.split() or [""]
        if key == "ENCODING":
            code = int(arg[0])
        elif key == "DWIDTH":
            advance = int(arg[0])
        elif key == "BBX":
            w, h, x, y = map(int, arg)
        elif key == "BITMAP":
            bits = [bin(int(r, 16) | 1 << len(r) * 4)[3:3 + w] for r in (next(lines) for _ in range(h))]
            glyphs[code] = advance, x, h + y, np.array([[c == "1" for c in b] for b in bits], bool).reshape(h, w)
    if name == "helvB08":       # its u ends in an open row: with a shadow it reads as a 4
        glyphs[ord("u")][3][3:] = [[1, 1, 0, 1], [1, 1, 1, 1]]
        # its N reads as an H, its V as a Y: wider ones
        for c, rows in {"N": ("11..11", "111.11", "111111", "11.111", "11..11", "11..11"),
                        "V": ("11..11", "11..11", "11..11", ".1111.", ".1111.", "..11..")}.items():
            glyphs[ord(c)] = 7, 0, 6, np.array([[p == "1" for p in r] for r in rows])
    return glyphs


def pixel(name, text, track=0):
    """Text in a bitmap font. The mask starts at the first ink column and at the top of the tall letters."""
    glyphs = bdf(name)
    top = glyphs[ord("l")][2]
    out, x = np.zeros((top + 5, 20 + sum(glyphs[ord(c)][0] + track for c in text)), bool), 4
    for c in text:
        advance, dx, up, g = glyphs[ord(c)]
        assert up <= top, c
        out[top - up:top - up + g.shape[0], x + dx:x + dx + g.shape[1]] |= g
        x += advance + track
    ink = np.flatnonzero(out.any(0))
    return out[:np.flatnonzero(out.any(1))[-1] + 1, ink[0]:ink[-1] + 1]


def outline(name, text, w, h, gap=0, slant=0.0):
    """Text in an outline font, stretched so that its capitals are h pixels high and the whole is w wide."""
    font = ImageFont.truetype(str(FONTS / name), 200)
    box = font.getbbox("H")
    big = Image.new("L", (int(font.getlength(text)) + 400 + 200 * len(text), 420))
    draw, x = ImageDraw.Draw(big), 100
    for i, c in enumerate(text):       # kerned: a letter starts where the text up to it ends
        draw.text((x + font.getlength(text[:i + 1]) - font.getlength(c) + i * gap, 100 - box[1]), c, 255, font)
    if slant:
        big = big.transform(big.size, Image.AFFINE, (1, slant, -100 * slant, 0, 1, 0), Image.BICUBIC)
    a = np.asarray(big)
    ink = np.flatnonzero(a.any(0))
    high = box[3] - box[1]
    below = max(0, round((np.flatnonzero(a.any(1))[-1] + 1 - 100 - high) * h / high))
    piece = big.crop((ink[0], 100, ink[-1] + 1, 100 + round((h + below) * high / h)))
    return np.asarray(piece.resize((w, h + below), Image.BOX)) > 127


def grow(mask, r, square=False):
    """The mask with a border of r pixels round it (the result is 2r wider and higher)."""
    out = np.pad(mask, r)
    if square:      # sideways, then up and down
        for axis in (1, 0):
            out = np.logical_or.reduce([np.roll(out, d, axis) for d in range(-r, r + 1)])
        return out
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1:
                out |= np.pad(mask, ((r + dy, r - dy), (r + dx, r - dx)))
    return out


def put(px, mask, x, y, value):
    """value: a number, or one a mask row."""
    h, w = mask.shape
    assert x >= 0 and y >= 0 and x + w <= px.shape[1] and y + h <= px.shape[0], f"text at {x},{y} {w}x{h} outside {px.shape[1]}x{px.shape[0]}"
    rows = np.broadcast_to(np.asarray(value).reshape(-1, *[1] * (px.ndim - 1)) if np.ndim(value) == 1 and px.ndim == 2 else value, (h, w) + px.shape[2:])
    px[y:y + h, x:x + w][mask] = rows[mask]


def shadowed(px, mask, x, y, ink, shadow, steps=((1, 1), (1, 0), (0, 1))):
    for dx, dy in steps:
        put(px, mask, x + dx, y + dy, shadow)
    put(px, mask, x, y, ink)


def centred(mask, x, w):
    if mask.shape[1] > w:
        raise ValueError(f"text of {mask.shape[1]} px in a space of {w}")
    return x + (w - mask.shape[1]) // 2


# ---- taking the Japanese away

def rowfill(px, x, y, w, h, ink):
    """Each row gets its commonest number that is not an ink number: for plates shaded from top to bottom."""
    for r in range(y, y + h):
        n = np.bincount(px[r, x:x + w], minlength=256)
        n[list(ink)] = 0
        px[r, x:x + w] = n.argmax()


def nearest(rgb, pal, allowed):
    allowed = np.asarray(sorted(allowed))
    return allowed[((rgb[..., None, :].astype(int) - pal[allowed]) ** 2).sum(-1).argmin(-1)]


def unveil(p, x, y, w, h, period, ink):
    """Letters on art that repeats every `period` rows: the nearest copy with no letter there gives the pixel. What every
    copy hides is blended from its left and right."""
    px = p.px[y:y + h, x:x + w]
    shown = ~np.isin(px, ink)
    known, old = shown.copy(), px.copy()
    for r, c in zip(*np.nonzero(~shown)):
        copies = [k for k in range(r % period, h, period) if shown[k, c]]
        if copies:
            px[r, c], known[r, c] = old[min(copies, key=lambda k: abs(k - r)), c], True
    for row, good in zip(px, known):
        if not good.all():
            rgb = p.rgb(row)
            blend = [np.interp(np.flatnonzero(~good), np.flatnonzero(good), rgb[good, c]) for c in range(3)]
            row[~good] = nearest(np.stack(blend, 1), p.pal, set(row[good].tolist()))


# ---- the groups

def part(mask, x, y, w, h):
    return mask & np.pad(np.ones((h, w), bool), ((y, 240 - y - h), (x, 640 - x - w)))


# The planet behind each title: centre x, y and radii of its outline
PLANETS = {"TMO": (297, 56, 36, 21), "TCH": (297, 56, 36, 21), "TMC": (297, 56, 36, 21), "TMR": (328, 70, 62, 30),
           "TVI": (270, 85, 106, 60), "TJP": (402, 131, 227, 114)}


# The outline of the winged horse in front of the planet, down to row 104 (below it nothing was ever hidden)
STATUE = ((240, 42), (242, 42), (243, 50), (244, 62), (246, 70), (250, 76), (254, 82), (258, 87), (262, 90), (268, 94), (275, 96), (282, 95), (288, 92),
          (292, 88), (295, 91), (299, 91), (302, 88), (306, 93), (314, 97), (322, 98), (328, 94), (336, 87), (345, 83), (345, 104), (256, 104), (250, 98), (240, 88), (232, 82), (226, 76), (224, 72), (228, 62), (234, 55), (238, 48))


@lru_cache(None)
def screen(name):
    return Screen(bytearray(disc.read(f"DM/TI/{name}.M"))).old


RIBBON = (278, 92), (284, 84), (298, 79), (328, 72), (328, 78), (304, 83), (290, 90)      # Sailor Moon's only, from the head to where it is in sight


@lru_cache(None)
def shape(points):
    picture = Image.new("1", (640, 240))
    ImageDraw.Draw(picture).polygon(points, fill=1)
    return np.array(picture)


def horse():
    return shape(STATUE)


@lru_cache(None)
def subtitle():
    """The old subtitle where it crosses the planet and the statue, as in `aligned` pictures. It is the same in all six titles:
    white, bluish or (the small kana) black in every one of them, so what shows between its strokes is told apart."""
    a = np.stack([aligned(n, screen(n)) for n in PLANETS])
    high, low = a.max(-1), a.min(-1)
    bluish = ((a[..., 2] - a[..., :2].mean(-1)).min(0) > 20) & (high.min(0) > 60)
    return grow(part((low.min(0) > 184) | bluish, 205, 76, 138, 28) | part(high.max(0) < 24, 205, 76, 138, 12), 1)[1:-1, 1:-1]


@lru_cache(None)
def logo(name):
    """The original title and masks of it: letters of the name, all old lettering with its border, what else is no background
    (the S, its orbit, (C) ANGEL), the planet."""
    old = screen(name)
    r, g, b = old[..., 0], old[..., 1], old[..., 2]
    high, low = old.max(-1), old.min(-1)
    # Jupiter's letters go down to a dark green and its planet is brown; elsewhere darker colours belong to the planet
    vivid = ((high > 88) & (g >= r) if name == "TJP" else high > 190) & (low < high * 0.3) | (r > 200) & (b > 120) & (r - g > 60)
    name_ink = part(vivid, 36, 30, 304, 48) | part(vivid, 340, 30, 35, 30) | part(vivid, 340, 60, 20, 18)
    magenta = (r > 88) & (b > 88) & (g < 72)
    ink = name_ink | part(vivid, 66, 12, 184, 18) | part(magenta, 110, 203, 420, 16)
    ink |= part((low > 200) | (b > r + 20) & (b > 128), 82, 76, 123, 28) | part(low > 190, 330, 36, 40, 34)      # and the sparkle
    hide = np.zeros((240, 640), bool)
    for dy in (-1, 0, 1, 2):        # the border of the letters
        for dx in range(-3, 5):
            hide |= np.roll(ink, (dy, dx), (0, 1))
    hide |= part(high < 24, 82, 76, 123, 28)        # the black border of the kana
    glow_ = grow(hide, 2, True)[2:-2, 2:-2]
    hide |= part(glow_, 0, 0, 640, 30) | part(glow_, 0, 30, 212, 80)        # and a faint glow, on the sky and the pillars
    x, y, w, h = PLANETS[name]
    ys, xs = np.mgrid[:240, :640]
    planet = ((xs - x) / w) ** 2 + ((ys - y) / h) ** 2 < 1
    if name == "TVI":
        planet[:, :211] = False     # behind the pillar
    if name == "TJP":
        planet[:, 156:211] = False
        planet[60:, 134:156] = True     # with a moon of its own
    shift = -(name == "TVI")        # see `aligned`
    hide |= np.roll(subtitle(), shift, 1)
    beside = part(~np.roll(horse(), shift, 1), 205, 30, 250, 74)      # over sky and planet the rest of the border is plain to see
    hide |= beside & grow(part(low > 120, 205, 76, 138, 28), 1)[1:-1, 1:-1]
    fringe = (high < {"TVI": 130, "TMO": 50, "TCH": 50}.get(name, 24)) | (3 * g <= b) & (b > r + 30) | ~planet & (g < 12) & (high < 72)
    hide |= beside & grow(hide, 3, True)[3:-3, 3:-3] & fringe
    other = part(grow(magenta, 2)[2:-2, 2:-2], 110, 217, 260, 20) | part(grow(vivid & ~ink, 3)[3:-3, 3:-3], 340, 0, 300, 110)
    return old, vivid, name_ink, hide, other & ~hide, planet


def aligned(name, a):
    """A picture or mask of this title, moved to where the others have the same thing: Venus's is a pixel further left,
    Sailor Moon's left pillar two pixels further right."""
    if name == "TVI":
        return np.roll(a, 1, 1)
    if name == "TMO":
        a = a.copy()
        a[:, 48:134] = a[:, 50:136].copy()
    return a


def fill(px, hole, source):
    """The hole takes colours from the source pixels round it, the near ones first, then is evened out."""
    def around(a):
        return np.roll(a, 1, 0) + np.roll(a, -1, 0) + 0.5 * np.roll(a, 1, 1) + 0.5 * np.roll(a, -1, 1)
    ys, xs = np.nonzero(hole)
    near = np.s_[max(ys.min() - 12, 0):ys.max() + 13, max(xs.min() - 12, 0):xs.max() + 13]      # for speed
    px, hole, source = px[near], hole[near], source[near]       # px is a view: the caller's picture changes
    out, filled = px.astype(float), source.copy()
    total, seen = np.where(source[..., None], out, 0), source.astype(float)
    while (hole & ~filled).any():
        total, seen = (around(total) + total) / 4, (around(seen) + seen) / 4
        now = hole & ~filled & (seen > 1e-6)
        out[now] = total[now] / seen[now][:, None]
        filled |= now
        assert now.any() or (seen > 0).any(), "nothing to fill from"
    for _ in range(12):
        weight = around(filled.astype(float))
        out[hole] = (around(np.where(filled[..., None], out, 0)) / np.maximum(weight, 0.5)[..., None])[hole]
    px[hole] = out[hole].astype(int) >> 3 << 3


@lru_cache(None)
def statue():
    """(mask, picture) of the winged horse, the same in all six titles: what any of them shows, the rest filled from its own greys."""
    mask, px, known = horse(), np.zeros((240, 640, 3), int), np.zeros((240, 640), bool)
    seen = [(n, aligned(n, logo(n)[0]), ~aligned(n, logo(n)[3]) & ~aligned(n, logo(n)[4])) for n in PLANETS]
    for (n, a, a_seen), (m, b, b_seen) in combinations(seen, 2):        # two agree, or it is grey where the sky would be blue
        now = ~known & a_seen & b_seen & (np.abs(a - b).max(-1) <= 24) & (({n, m} & {"TVI", "TJP"} != set()) | (np.ptp(a, -1) < 40))
        px[now], known = a[now], known | now
    for n, a, a_seen in seen:
        if n not in ("TVI", "TJP"):
            now = ~known & a_seen & (np.ptp(a, -1) < 40)
            px[now], known = a[now], known | now
    body = np.zeros_like(mask)
    body[104:112, 262:345] = True       # in plain sight below the subtitle
    fill(px, mask & ~known, (mask | body) & known & (np.ptp(px, -1) < 48))
    return mask, px


def background(name):
    """The title with no lettering in rows 0-110. All six have the same pillars, sky and statue behind the letters, so
    most of a hidden spot is in plain sight in another title; only the planets differ. Two titles have to agree on a pixel:
    the letters glow."""
    old, _, _, hide, other, planet = logo(name)
    top = np.s_[:118]
    px, hole, other, mine = (aligned(name, a)[top].copy() for a in (old, hide, other, planet))
    animal, greys = (a[top] for a in statue())
    px[hole & animal] = greys[hole & animal]
    hole &= ~animal
    seen = []
    for n in PLANETS:
        if n != name:
            theirs = [aligned(n, a)[top] for a in logo(n)]
            if {n, name} == {"TMO", "TCH"}:     # the same moon: one is enough
                same = hole & mine & ~theirs[3] & ~theirs[4]
                px[same] = theirs[0][same]
                hole &= ~same
            seen.append((theirs[0], ~theirs[3] & ~theirs[4] & ~grow(theirs[5], 4, True)[4:-4, 4:-4]))
    take = np.zeros_like(hole)
    for (a, a_seen), (b, b_seen) in combinations(seen, 2):
        now = hole & ~take & ~mine & a_seen & b_seen & (np.abs(a - b).max(-1) <= 8)
        px[now] = a[now]
        take |= now
    left = hole & ~take
    for x in range(30, 212):        # the pillars and the sky between them are the same from top to bottom
        rows, column = np.arange(len(px)), left[:, x]
        good = ~column & ((px[:, x].max(-1) < 80) | (not 139 <= x < 152))       # no stars
        for c in range(3):
            px[column, x, c] = np.interp(rows[column], rows[good], px[good, x, c])
        left[:, x] = False
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    grey, high = np.ptp(px, -1) < 32, px.max(-1)
    if name == "TMO":
        band = shape(RIBBON)[top] & left & ~mine
        fill(px, band, (r > b + 60) & (g > b + 60) & ~left & ~mine & ~other & (np.arange(118) > 70)[:, None])
        left &= ~band
    planets = {"TMC": (high > 90) & (b >= r), "TMR": r > g + 40, "TVI": ~grey & (r >= g) & (g > 100)}
    clean = {True: ~animal & planets.get(name, ~grey & (r >= b)),       # no statue, no sky
             False: ~animal & (3 * g > b) & (r <= b + 24) & (high < 80) & ((b > r + 24) | (np.arange(118) < 74)[:, None])}  # no ribbon, stars, statue
    for inside in (True, False):
        side = mine == inside
        if (left & side).any():
            fill(px, left & side, side & ~left & ~other & clean[inside])
    if name == "TVI":
        px = np.roll(px, -1, 1)
    if name == "TMO":
        px[:, 50:136] = px[:, 48:134].copy()
    return np.where(hide[top][..., None], px, old[top])


def title(name):        # G1-G3: the logo with the name of the last story winner
    def draw(f, t):
        p = Screen(f.data)
        f.pictures.append(p)
        px = p.px
        old, vivid, name_ink, hide, other, *_ = logo(name)
        px[:118] = background(name)
        good, rows = ~hide & ~other, np.arange(240)
        for x in np.flatnonzero(hide[118:].any(0)):       # the copyright line, on the steps
            low = hide[:, x] & (rows >= 118)
            for c in range(3):
                px[low, x, c] = np.interp(rows[low], rows[good[:, x]], old[good[:, x], x, c])

        def text(m, x, y, colours, edge, wide):
            """wide: how far the border goes sideways; these pixels are half as wide as high."""
            for dx in range(-wide + 1, wide):
                put(px, grow(m, 1, True), x - 1 + dx, y - 1, np.array(edge))
            for i in range(m.shape[0]):
                put(px, m[i:i + 1], x, y + i, colours[i * len(colours) // m.shape[0]])

        def middle(mask):
            return np.median(old[mask], 0).astype(int) >> 3 << 3
        text(outline("RacingSansOne-Regular.ttf", t["G01_over"], 190, 12), 70, 16, [middle(part(vivid, 70, 14, 176, 15))], (0, 0, 0), 1)
        word = t[f"G03_{name}"]
        shades = [middle(name_ink & (rows == y)[:, None]) for y in range(33, 73)]
        m = outline("RacingSansOne-Regular.ttf", word, min(312, len(word) * 27), 34)
        text(m, 44, 37, shades, (0, 0, 0), 3)
        x, y = 44 + m.shape[1], 44      # the sparkle on the last letter
        for dx in range(-22, 23):
            for dy in range(-11, 12):
                across, down = abs(dx) / 2, abs(dy)
                if min(across, down) < 0.6 or across == down < 6 or across ** 2 + down ** 2 < 8:
                    px[y + dy, x + dx] = 248
        text(pixel("ncenB14", t["G01_sub"], 1), 86, 85, [np.array(c) for c in ((168, 176, 224), (128, 136, 200), (96, 96, 168))], (248, 248, 248), 1)
        text(pixel("helvB12", t["G01_copy"], 2), 113, 206, [np.array((248, 0, 248))], (0, 0, 0), 1)
    return draw


FRONT = {354: 0, 355: 26, 356: 42, 357: 62, 358: 82, 359: 97, 360: 110, 361: 122, 362: 132, 363: 144, 364: 156, 365: 166, 366: 178, 367: 190}

# The moon in frames 354-384 (centre x, y, radius), fitted to the pixels no letter hides; from 390 on it stands still
MOONS = ((151, 100, 77), (151, 101, 78), (152, 103, 80), (152, 106, 81), (152, 109, 83), (152, 112, 85), (151, 116, 87), (152, 120, 90),
         (153, 125, 93), (152, 130, 96), (153, 137, 100), (152, 143, 104), (152, 150, 108), (154, 160, 115), (153, 168, 120), (151, 174, 123),
         (149, 183, 127), (153, 197, 138), (154, 209, 146), (149, 216, 147), (152, 234, 160), (150, 242, 163), (142, 248, 161), (147, 267, 176),
         (148, 281, 185), (154, 297, 199), (141, 292, 184), (143, 303, 192), (150, 322, 209), (150, 331, 215), (152, 339, 221))
MOON_AT_REST = 151, 337, 216
EARTHS = {371: 78, 372: 77, 373: 75, 374: 74, 375: 72, 376: 71, 377: 68, 378: 68, 379: 67, 380: 66, 381: 65, 382: 64}     # centre y; x 152, radius 42


class Shot:
    """One movie frame, for the before / after pictures."""

    def __init__(self, number, old, px):
        self.start, self.old, self.px = number, old, px

    def rgb(self, px=None):
        return (self.px if px is None else px).astype(np.uint8)

    def store(self):
        pass


def opening(f, t):      # G24: the logo writes itself from left to right (FRONT: how far it is), shines gold, flashes, and stays
    movie = mdec.Movie(f.data)
    final = movie.frame(401).pixels()
    r, g, b = np.moveaxis(final, -1, 0)
    area = np.zeros((192, 304), bool)
    area[54:122, 12:184] = True
    small = area & (r > 150) & (b > 130) & (g < 170)
    small[73:] = False
    big = area & (r > 190) & (b < 110)
    big[:73], big[:, 183:] = False, False
    big[97:, 176:] = False      # the S
    letters = small | big
    letters[84:112, 160:178] |= r[84:112, 160:178] > 200        # the sparkle
    dots = np.zeros_like(area)      # two yellow stars on the small line
    dots[52:73, 12:122] = ((r > 100) & (g > 100) & (b < 0.7 * g))[52:73, 12:122]
    old_letters = grow(letters | dots, 4)[4:-4, 4:-4] & (np.arange(304) < 183)
    over = outline("RacingSansOne-Regular.ttf", t["G01_over"], 92, 11)
    word = outline("RacingSansOne-Regular.ttf", t["G03_TMO"], 156, 34)
    new = np.zeros((192, 304), bool)
    put(new, over, 30, 58, True)
    put(new, word, 16, 79, True)
    columns = np.arange(304)
    for number in range(354, 402):
        frame = movie.frame(number)
        old = frame.pixels()
        front = FRONT.get(number, 999)
        hide = (old_letters if number > 389 else grow(letters, 4)[4:-4, 4:-4] & (columns < 183)) & (columns < front + 14)     # gold is thicker
        if number <= 367:       # the letters being written glow far beyond their edge
            bright = area & (old.max(-1) > 225) & (old.sum(-1) > 480) & (columns < front + 26)
            hide |= area & grow(bright, 4)[4:-4, 4:-4]
        elif number < 390:      # a gold fringe; the moon is not as orange
            hide |= grow(hide, 7, True)[7:-7, 7:-7] & (old[..., 0] - old[..., 2] > 85) & (columns < 183)
            hide = grow(hide, 1)[1:-1, 1:-1] & (columns < 183)
        flash = 387 <= number <= 389
        if flash:       # the big letters are white on white
            hide[78:] = False
        rgb = old.copy()
        box = np.s_[40:136, :200]       # hide lies inside
        part, hole = rgb[box], hide[box]

        def around(a):
            return np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)

        def beyond(x, y, radius):       # how far outside the circle
            return (np.hypot(columns - x, np.arange(192)[:, None] - y) - radius)[box]
        moon = beyond(*MOONS[number - 354] if number < 385 else MOON_AT_REST)
        earth = beyond(152, EARTHS.get(number, 63), 42) if number > 370 and not flash else np.full_like(moon, 9)
        gold = (old[..., 0] - old[..., 2])[box]     # the ribbon of the S lies beside the last letter
        for side, source in ((moon < 0, (moon < -2) & (gold < 85)), ((moon >= 0) & (earth < 0), (moon > 2) & (earth < -2) & (gold < 20)),
                             ((moon >= 0) & (earth >= 0), (moon > 2) & (earth > 2) & (gold < 20))):       # each is filled from itself
            todo, source = hole & side, source & ~hole
            if not todo.any():
                continue
            total, seen, filled = np.where(source[..., None], part, 0), source.astype(float), ~todo
            for _ in range(150):     # ever wider blurs; each hole pixel takes the first that reaches it
                total, seen = (around(total) + total) / 5, (around(seen) + seen) / 5
                now = ~filled & (seen > 1e-12)
                part[now] = total[now] / seen[now][:, None]
                filled |= now
            assert filled.all(), number
            for _ in range(12):
                weight = around(side.astype(float))
                part[todo] = (around(np.where(side[..., None], part, 0)) / np.maximum(weight, 1)[..., None])[todo]
        glow_ = np.array((255, 255, 190.0))
        if number <= 367:       # the light the letters are written with
            tip = new * np.clip(1 - np.abs(columns - front + 14) / 14, 0, 1)
            for _ in range(9):
                tip = (around(tip) + tip) / 5
            tip = np.minimum(tip * 1.3, 1)[..., None]
            rgb = rgb * (1 - tip) + glow_ * tip
        clean, drawn_ = rgb.copy(), new & (columns < front)
        if not 385 <= number <= 389:
            shade = (grow(new, 1, True)[1:-1, 1:-1] & (columns < front - 26)) & ~drawn_
            rgb[shade] *= 0.45
        for rows, source, y0, y1 in ((range(56, 73), small, 58, 71), (range(74, 122), big, 74, 119)):
            settled = source & (columns < front - 24)
            for y in rows:
                line = drawn_[y]
                if not line.any():
                    continue
                spot = min(max(y, y0 + 1), y1 - 1) if source is small else min(74 + (y - 79) * 45 // 34, y1 - 1)
                from_ = settled[max(spot - 1, 0):spot + 2]
                colour = np.median(old[max(spot - 1, 0):spot + 2][from_], 0) if from_.sum() > 5 else glow_
                rgb[y, line] = colour
                fresh = np.clip((columns - (front - 24)) / 12, 0, 1)[line, None]
                rgb[y, line] = rgb[y, line] * (1 - fresh) + glow_ * fresh
        solid = np.clip((front - columns) / 10, 0, 1)[:, None]      # the tip fades out
        rgb = rgb * solid + clean * (1 - solid)
        if number >= 390:
            for dy in range(-7, 8):
                for dx in range(-7, 8):
                    if not dx * dy or abs(dx) == abs(dy) < 4 or dx * dx + dy * dy < 5:
                        rgb[84 + dy, 170 + dx] = 250
        changed = np.abs(rgb - old).max(-1) > 1
        numbers = {i for i, x, y in frame.places() if changed[y:y + 16, x:x + 16].any()}
        before = [list(mb) for mb in frame.blocks]
        for drop in range(12):
            frame.blocks = [list(mb) for mb in before]
            frame.replace(rgb, numbers, drop)
            if movie.store(number, frame.encode()):
                break
        else:
            raise ValueError(f"no room for frame {number}")
        f.pictures.append(Shot(number, old, frame.pixels()))


def title_menu(f, t):      # G4-G7: five 32x32 letters a word, each on its own quad with about 4 pixels between them
    first = [f.tim(o) for o in range(0, 0x2D00, 0x240)]
    seen = np.stack([p.px for p in first])
    shade = [np.bincount(seen[:, r][seen[:, r] != 15], minlength=16).argmax() for r in range(32)]
    shade[:3], shade[29:] = [shade[3]] * 3, [shade[28]] * 3
    for word in range(4):
        text = t[f"G{word + 4:02}"].ljust(10)
        for i, p in enumerate(first[word * 5:word * 5 + 5]):
            p.px[:] = 15
            for x, c in zip((2, 18), text[i * 2:i * 2 + 2]):
                if c != " ":
                    m = outline("RussoOne-Regular.ttf", c, 6 if c == "I" else 12, 26)
                    put(p.px, m, x + (12 - m.shape[1]) // 2, 3, shade[3:29])
    for i in range(3):      # the header's place in VRAM
        struct.pack_into("<2H", f.data, (12 + i) * 0x240 + 56, 904 + i * 8, 320)


def title_models(f, t):     # VERSUS and PRACTICE shared their last three letters (mode): PRACTICE gets its own, in empty VRAM
    for i in range(3):
        for face in range(4):
            o = (12 + i) * 0xD0 + 0x28 + face * 0x20 + 4
            for corner in range(4):
                u, v = f.data[o + corner * 4], f.data[o + corner * 4 + 1]
                f.data[o + corner * 4:o + corner * 4 + 2] = u % 32 + 32 + i * 32, v % 32 + 64
            struct.pack_into("<H", f.data, o + 6, 0x1E)


def options(f, t):
    p = f.tim(0xDEC0)       # G8
    rowfill(p.px, 11, 28, 117, 17, (0xA, 0xD, 0xE, 1, 5, 8, 2, 0xF, 4, 3))
    for i in range(3):
        p.px[i * 24 + 4:i * 24 + 21, 11:128] = p.px[28:45, 11:12]      # the second plate's shades: least hidden
        m = pixel("helvB12", t[f"G08_{i + 1}"])
        x = centred(m, 11, 114)
        put(p.px, m, x - 1, i * 24 + 7, 1)
        shadowed(p.px, m, x, i * 24 + 7, 0xA, 0xE)
    p = f.tim(0xF580)       # G9
    for i, w in enumerate((124, 62)):
        rowfill(p.px, 5, i * 24 + 2, w - 7, 12, (6, 0xE, 0xF, 1, 4))
        m = pixel("helvB12", t[f"G09_{i + 1}"])
        shadowed(p.px, m, centred(m, 6, w - 11), i * 24 + 4, 6, 0xE)
    p = f.tim(0x8A80)       # G10
    p.px[16:192, 0:184] = 0
    for i, (x, y) in enumerate([(0, 16), (0, 40), (0, 64), (0, 88), (0, 112), (0, 128), (0, 144), (0, 160), (0, 176),
                                (96, 16), (96, 32), (96, 48), (96, 72), (96, 88), (96, 104), (96, 120), (96, 136), (96, 152), (96, 168)]):
        put(p.px, pixel("helvB12", t[f"G10_{i + 1:02}"].rstrip(":")), x + 1, y + 3, 1)
        if t[f"G10_{i + 1:02}"].endswith(":"):
            put(p.px, pixel("helvB12", ":"), x + (75 if y < 144 else 87), y + 3, 1)
    help_screen(f.tim(0x10C40), f.tim(0x1FE60), t)


def help_screen(a, b, t):       # G11: one picture of 320x240 in two halves, each with its own palette
    rgb = np.concatenate([a.rgb(), b.rgb()], 1).astype(int)
    old = rgb.copy()

    def plate(x, y, w, h, keep):
        """keep: columns of the same plate that show no letter."""
        rgb[y:y + h, x:x + w] = np.median(old[y:y + h, list(keep)], 1).astype(int)[:, None]

    def text(name, words_, x, y, colour, w=0):
        m = pixel(name, words_)
        put(rgb, m, centred(m, x, w) if w else x, y, np.array(colour))
    dark = {"A": (24, 0, 88), "B": (40, 40, 0), "C": (0, 32, 72), "S": (72, 24, 0)}
    for k, x, y, w in (("B", 25, 20, 72), ("A", 15, 70, 72), ("S", 223, 20, 72), ("C", 233, 70, 72)):
        plate(x, y, w, 15, (x - 1, x + w))
        text("helvB12", t[f"G11_{k}"], x, y + 3, dark[k], w)
    for k, x, y, w in (("B", 32, 39, 75), ("A", 19, 90, 75), ("S", 212, 39, 76), ("C", 225, 90, 76)):
        plate(x, y, w, 23, (x - 1, x - 1))
        for i, line in enumerate(t[f"G11_{k}2"].split("[n]")):
            text("helvB10", line, x + 3, y + 1 + i * 11, dark[k])
    # the patterned background repeats every 80 x 64 pixels
    letters = np.zeros((240, 320), bool)
    for x, y, w, h in ((10, 124, 68, 20), (101, 135, 10, 8), (187, 124, 67, 20), (277, 135, 10, 8), (8, 152, 304, 82)):
        letters[y:y + h, x:x + w] = True
    back = np.zeros((64, 80, 3), int)
    clean = ~letters & (old[..., 0] <= 24) & (old[..., 2] <= 24)
    for y in range(64):
        for x in range(80):
            ys, xs = np.mgrid[y:240:64, x:320:80]
            ok = clean[ys, xs]
            back[y, x] = np.median(old[ys, xs][ok], 0) if ok.any() else 0
    ys, xs = np.nonzero(letters)
    rgb[ys, xs] = back[ys % 64, xs % 80]
    for key, right, comma in (("G11_light", 74, 103), ("G11_heavy", 250, 279)):
        text("helvB14", t[key], right - pixel("helvB14", t[key]).shape[1], 128, (248, 208, 144))
        text("helvB14", ",", comma, 128, (248, 208, 144))
    for i, line in enumerate(t["G11_help"].split("[n]")):
        text("helvB14", line, 8, 160 + i * 24, (248, 248, 0), 304)
    changed = (rgb != old).any(-1)
    for p, x in ((a, 0), (b, 256)):
        part = changed[:, x:x + p.px.shape[1]]
        p.px[part] = nearest(rgb[:, x:x + p.px.shape[1]][part], p.pal, set(np.unique(p.old).tolist()))


def glow(p, text, box, shades, edge):
    """G12, G13: letters shaded from top to bottom with a dark glow. shades: top to bottom; edge: inside to outside."""
    p.px[:] = 0
    x, y, w, h = box
    m = outline("RussoOne-Regular.ttf", text, w, h, slant=0.12)
    for r in range(len(edge), 0, -1):
        put(p.px, grow(m, r), x - r, y - r, edge[r - 1])
    put(p.px, m, x, y, [shades[min(i * len(shades) // h, len(shades) - 1)] for i in range(m.shape[0])])


def select(f, t):
    glow(f.tim(0x5400), t["G12"], (3, 4, 65, 14), (1, 2, 3, 4, 5, 7, 8), (0xC, 0xD, 0xE))
    glow(f.tim(0x57A0), t["G13"], (3, 4, 48, 14), (1, 2, 3, 4, 5, 7, 8), (0xC, 0xD, 0xE))
    p = f.tim(0x6E00)       # G14: eight plates, drawn as four times the same pair; the words run into the frames
    unveil(p, 10, 4, 46, 113, 29, (0xD7, 0xF3, 0xFF))
    for i in range(8):
        y = round(5.7 + i * 14.5)
        m =pixel("helvB10", t[f"G14_{i + 1}"])
        x = centred(m, 9, 46)
        put(p.px, m, x - 1, y, 0xFF)
        shadowed(p.px, m, x, y, 0xD7, 0xF3)
    for offset, key in ((0x9020, "G15"), (0x9260, "G16")):
        p = f.tim(offset)
        rowfill(p.px, 6, 3, 51, 11, (7, 0xC, 0xE, 0xF))
        m = pixel("helvB10", t[key])
        shadowed(p.px, m, centred(m, 5, 53), 4, 7, 0xE)
    customize(f.tim(0x3540), f.tim(0x3D00))


def customize(p, right):
    """ABILITY CASTOMIZE SYSTEM: the original's spelling mistake. The A becomes a U made of the O's lower half and sides."""
    o = np.concatenate([p.old, right.old], 1)[:, [*range(149, 158), *range(160, 165)]]
    o[3:10] = o[10]
    o[2] = [0xE, 8, 6, 5, 5, 6, 9, 0xD, 0xD, 9, 2, 2, 4, 7]
    o[1] = [0xE, 0xB, 9, 8, 8, 9, 0xB, 0xD, 0xD, 0xB, 6, 6, 7, 0xA]
    o[0] = p.old[0, 100]
    px = p.px[1:22, 109:124]
    px[:] = 0xE
    p.px[1:22, 109:123] = o[1:22]


def plates(offset):
    def draw(f, t):     # G17, G18
        p = f.tim(offset)
        for i in range(10):
            x, y = i % 2 * 128, i // 2 * 40
            rowfill(p.px, x + 11, y + 16, 106, 9, (4, 2, 1))
            text = t[f"G17_{i + 1:02}"]
            m = pixel("helvB08", text, 1) if len(text) < 20 else pixel("helvB08", text.replace(" ", "  "))
            shadowed(p.px, m, centred(m, x + 10, 107), y + 16, 4, 2, ((1, 1),))
    return draw


def credits(f, t):      # G19
    pages = [f.tim(0x200 + i * 0x9640) for i in range(14)]
    inks = []
    for p in pages:     # two pages have their palette in another order
        inks.append(int(p.pal[:, 1].argmax()))
        p.px[:] = np.bincount(p.old.reshape(-1)).argmax()
    for key, text in t.items():
        if key.startswith("stf"):
            page, kind, y = key[3:].split("_")
            px, y, ink = pages[int(page) - 1].px, int(y) + 2, inks[int(page) - 1]
            font = "helvB12" if kind == "h" else "helvR12"
            if kind == "p":
                left, right = (pixel(font, s) if s else None for s in text.split("|"))
                put(px, left, 150 - left.shape[1], y, ink)
                if right is not None:
                    put(px, right, 170, y, ink)
            else:
                m = pixel(font, text)
                put(px, m, centred(m, 8, 304), y, ink)


MOVES = {       # file: the x where each move's button word starts
    "PCB": (153, 153, 160, 175), "PJP": (155, 183, 153, 177), "PMC": (151, 193, 149, 180), "PMN": (158, 190, 160, 176), "PMZ": (150, 186, 148, 186),
    "PNE": (123, 129, 186), "PPU": (152, 152, 188), "PST": (182, 151, 173), "PUR": (151, 151, 176), "PVI": (142, 142, 142, 181)}


def moves(name):
    def draw(f, t):     # G20
        p = f.picture(512, 256, 256, 8, struct.unpack_from("<256H", f.original))
        px, starts = p.px, MOVES[name]
        near = lambda x, y, w, h, rgb: int(nearest(np.array(rgb), p.pal, set(np.unique(p.old[y:y + h, x:x + w]).tolist())))
        blue = np.bincount(p.old[24:220, 20:236].reshape(-1)).argmax()
        white, black = near(12, 24, 160, 22, (248, 248, 248)), near(12, 24, 160, 22, (0, 0, 0))
        yellow, pink = near(starts[0], 48, 40, 22, (248, 240, 80)), near(starts[0], 48, 40, 22, (232, 0, 160))
        dark = np.flatnonzero((np.ptp(p.pal, 1) < 40) | (p.pal.sum(1) < 200) | (p.pal[:, 2] > p.pal[:, 0]))
        rowfill(px, 74, 3, 112, 17, dark.tolist())      # the banner is yellow, the letters are black, white and grey
        rowfill(px, 82, 20, 96, 1, dark.tolist())       # its lower edge, between the leaves: Mercury's name runs into it
        m = pixel("helvB12", t[f"{name}_name"])
        shadowed(px, m, centred(m, 64, 128), 7, white, black, ((1, 1), (1, 0), (0, 1), (-1, 0), (0, -1)))
        px[22:51, 186:246] = blue       # (facing right)
        step = 48 if len(starts) == 4 else 56
        bare = np.frombuffer(disc.read("SC/PNE.T"), np.uint8, 65536, 512).reshape(256, 256)[190:226, 224:248]
        frame = bare != bare[0, 0]      # the corner of the frame, the same in every list; no text over it in Neptune's
        for i, x in enumerate(starts):
            y = 24 + i * step
            px[y:y + 22, 10:246 if i else 186] = blue
            shadowed(px, pixel("helvB14", t[f"{name}_{i + 1}"]), 13, y + 5, white, black)
            y += 23 if step == 48 else 26
            area = p.old[y:y + 24]
            x = min((c for c in range(x - 7, x + 5) if (area[:, c] == blue).all()), key=lambda c: abs(c - x))
            low = y + (25 if step == 48 else 28)
            px[y - 2:low, x:248 if i else 246] = blue       # a leaf of the frame is beside the first
            px[190:226, 224:248][frame] = bare[frame]
            spots = [(x + 3, t[f"{name}_{i + 1}b"])]
            if f"{name}_{i + 1}a" in t:     # a condition in front of the arrows
                end = next(c for c in range(125, 145) if (area[:, c] == blue).all())
                px[y - 2:low, 40:end] = blue
                spots.append((end - 48, t[f"{name}_{i + 1}a"]))
            for x, text in spots:
                lines = text.split("[n]")
                masks = [(pixel("helvB14", text), y + 6)] if len(lines) == 1 else [(pixel("helvB10", s), y + 2 + k * 11) for k, s in enumerate(lines)]
                for m, top in masks:
                    put(px, grow(m, 1, True), x - 1, top - 1, pink)
                for m, top in masks:
                    put(px, m, x, top, yellow)
        for i, line in enumerate(t["G20_right"].split("[n]")):      # last: the first move's clearing reaches into it
            put(px, pixel("helvB10", line), 202, 25 + i * 11, white)
    return draw


def fight(f, t):        # G21-G23: palettes in 12 rows, 256 rows of status bar, 5 rows of calls, 10 names; 32 lines each
    clut = struct.unpack_from("<16H", f.original, 256)
    p = f.picture(268 * 128, 256, 480, 4, clut)
    english, old = disc.read("SC/AR.H"), p.old
    p.data[268 * 128:428 * 128] = english[268 * 128:428 * 128]
    p.__init__(p.data, 268 * 128, 256, 480, 4, clut)
    p.old = old     # for the before / after picture
    shades = [2] * 2 + [8] * 3 + [5] * 4 + [3] * 6 + [7] * 5
    for i in range(10):
        text, y = t[f"G21_{i + 1:02}"].upper(), 160 + i * 32
        p.px[y:y + 32] = 0
        w = min(236, round(len(text) * 15.5))
        m = outline("RussoOne-Regular.ttf", text, w, 20, gap=22)
        x = centred(m, 0, 256)
        put(p.px, grow(m, 3), x - 2, y + 4, 6)
        put(p.px, grow(m, 3), x - 3, y + 3, 4)
        put(p.px, grow(m, 2), x - 2, y + 4, 1)
        put(p.px, m, x, y + 6, shades[1:] + [7])


GROUPS = {**{f"DM/TI/{n}.M": title(n) for n in ("TMO", "TCH", "TJP", "TMC", "TMR", "TVI")}, "MV/SLOP.STR": opening, "DM/TI/TS.M": title_menu, "DM/TI/TS.D": title_models, "DM/OP.M": options, "DM/SLS.M": select, "DM/SLV.M": plates(0x1640), "DM/ED.M": plates(0x200),
          "DM/STF.M": credits, **{f"SC/{n}.T": moves(n) for n in MOVES}, **{f"SC/{n}.H": fight for n in ("AR", "LN", "TK")}}


@lru_cache(None)
def drawn():
    out = []
    for name, draw in GROUPS.items():
        f = File(name)
        draw(f, words())
        out.append(f)
    return out


def files():
    """{path on the disc: bytes}; kept in work/gfx until the drawing code, the wording, a font or the original changes."""
    tools = disc.ROOT / "tools"
    inputs = [tools / "gfx.py", tools / "mdec.py", tools / "disc.py", tools / "script.py", disc.ROOT / "script/graphics.tsv", *sorted(FONTS.iterdir())]
    key = hashlib.sha1(b"".join(p.read_bytes() for p in inputs) + (disc.ROOT / "rom.sha1").read_bytes()).hexdigest()
    kept = disc.ROOT / f"work/gfx/files-{key}.pickle"
    if not kept.is_file():
        out = {f.name: f.bytes() for f in drawn()}
        kept.parent.mkdir(parents=True, exist_ok=True)
        for p in kept.parent.glob("files-*.pickle"):
            p.unlink()
        part = kept.with_suffix(f".{os.getpid()}")
        part.write_bytes(pickle.dumps(out))
        os.replace(part, kept)
    return pickle.loads(kept.read_bytes())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    for f in drawn():
        for p in f.pictures:
            both = np.concatenate([p.rgb(p.old), p.rgb()], 1 if p.px.shape[0] > p.px.shape[1] / 2 else 0)
            Image.fromarray(both).save(target / f"{re.sub('[/.]', '_', f.name)}_{p.start:x}.png")
