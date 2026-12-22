"""state.py: RAM and VRAM out of a PCSX-Redux savestate (an unpacked protobuf file).

    python -X utf8 tools/state.py vram STATE.sstate OUT.png      # 1024x512, 16-bit colours; what is black in every state is free
    python -X utf8 tools/state.py free STATE.sstate..            # 64x32-halfword VRAM cells that are zero in all of them
"""
import sys
from pathlib import Path


def fields(d, lo, hi):
    """Yield (field number, start, size) of the length-delimited fields in d[lo:hi]."""
    def varint():
        nonlocal o
        r = s = 0
        while True:
            b = d[o]
            o, r, s = o + 1, r | (b & 127) << s, s + 7
            if b < 128:
                return r
    o = lo
    while o < hi:
        key = varint()
        if key & 7 == 0:
            varint()
        elif key & 7 == 2:
            n = varint()
            yield key >> 3, o, n
            o += n
        else:
            o += {1: 8, 5: 4}[key & 7]


def part(path, outer, inner):
    d = Path(path).read_bytes()
    _, lo, n = next(f for f in fields(d, 0, len(d)) if f[0] == outer)
    _, lo, n = next(f for f in fields(d, lo, lo + n) if f[0] == inner)
    return d[lo:lo + n]


def ram(path):
    return part(path, 3, 1)[:0x200000]


def vram(path):
    """512 rows of 1024 halfwords."""
    return part(path, 5, 3)[:0x100000]


if __name__ == "__main__":
    import numpy as np
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "vram":
        from PIL import Image
        v = np.frombuffer(vram(args[0]), "<u2").reshape(512, 1024)
        Image.fromarray(np.stack([(v >> s & 31) << 3 for s in (0, 5, 10)], 2).astype(np.uint8)).save(args[1])
    elif cmd == "free":
        used = sum(np.frombuffer(vram(a), "<u2").reshape(16, 32, 16, 64).any(axis=(1, 3)).astype(int) for a in args)
        print("each column is 64 halfwords, each row 32 lines: number of states that use the cell")
        for y, row in enumerate(used):
            print(f"{y * 32:3}", *(f"{n:3}" if n else "  ." for n in row))
    else:
        sys.exit(__doc__)
