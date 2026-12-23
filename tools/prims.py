"""prims.py: the textured sprites and quads a savestate's screen is drawn from: which VRAM rectangle, with which palette, where.

    python -X utf8 tools/prims.py STATE.sstate [VX,VY]     # only those whose texture page holds the VRAM halfword VX,VY

One line each: kind, texture page (VRAM x,y and bpp), palette (VRAM x,y), u,v and size in texels, screen position (without the
draw buffer's offset), colour. Packets of the last frames are still in RAM, so a sprite that has just gone can show up too."""
import struct
import sys

import state


def prims(ram):
    """{(kind, page x, page y, bpp, clut x, clut y, u, v, w, h, x, y, colour)}"""
    words, out = struct.unpack("<524288I", ram), set()
    s16 = lambda n: (n & 0xFFFF ^ 0x8000) - 0x8000
    page = lambda t: ((t & 15) * 64, (t >> 4 & 1) * 256, (4, 8, 16, 16)[t >> 7 & 3])
    clut = lambda c: ((c & 63) * 16, c >> 6 & 511)
    for i in range(0, len(words) - 16):
        n = words[i] >> 24
        if not 3 < n < 13:
            continue
        if words[i + 1] >> 24 == 0xE1 and n in (5, 6):      # draw mode, then the sprite
            t, j = words[i + 1] & 0x1FF, i + 2
            j += n == 6
        elif n in (9, 12):
            t, j = None, i + 1
        else:
            continue
        code, colour = words[j] >> 24, words[j] & 0xFFFFFF
        if t is not None and code & 0xFC == 0x64:
            xy, uv, wh = words[j + 1:j + 4]
            out.add(("sprite", *page(t), *clut(uv >> 16), uv & 255, uv >> 8 & 255, wh & 0xFFFF, wh >> 16, s16(xy), s16(xy >> 16), f"{colour:06x}"))
        elif t is None and code & 0xFC in (0x2C, 0x3C):
            step = 2 if n == 9 else 3
            xy, uv = [words[j + 1 + k * step] for k in range(4)], [words[j + 2 + k * step] for k in range(4)]
            us, vs = [p & 255 for p in uv], [p >> 8 & 255 for p in uv]
            if max(us) - min(us) and max(vs) - min(vs) and uv[1] >> 16 < 0x200:
                out.add(("quad", *page(uv[1] >> 16), *clut(uv[0] >> 16), min(us), min(vs), max(us) - min(us), max(vs) - min(vs),
                         min(map(s16, xy)), min(s16(p >> 16) for p in xy), f"{colour:06x}"))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    at = [int(n) for n in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
    for p in sorted(prims(state.ram(sys.argv[1]))):
        width = 256 * p[3] // 16
        if not at or p[1] <= at[0] < p[1] + width and p[2] <= at[1] < p[2] + 256:
            print("{:6} page {:4},{:3} {:2}bpp  clut {:4},{:3}  uv {:3},{:3} {:3}x{:<3}  at {:4},{:<4} {}".format(*p))
