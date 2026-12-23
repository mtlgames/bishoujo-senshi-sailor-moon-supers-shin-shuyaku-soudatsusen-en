"""mdec.py: read and write single frames of a PS1 movie (STR, 2336-byte sectors, MDEC version 3), macroblock by macroblock.

A macroblock that is not touched keeps its coded values, so a small edit costs a small patch and no picture quality.
Used by gfx.py for the logo in the opening movie; tested by tests/test_gfx.py."""
import struct
from functools import lru_cache

import numpy as np

SECTOR, HEAD, PAYLOAD = 2336, 40, 2016      # 8 bytes subheader + 32 bytes STR header, then the frame's data
ZIGZAG = sorted(range(64), key=lambda i: (i // 8 + i % 8, (i // 8 if (i // 8 + i % 8) % 2 else i % 8)))
QUANT = np.array([2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27, 29, 34, 37, 40,
                  22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83])
WAVE = np.array([[(0.5 if k else 0.5 ** 1.5) * np.cos((2 * n + 1) * k * np.pi / 16) for n in range(8)] for k in range(8)])

# MPEG-1 table B.14 without the sign bit: a number of leading zeros, the bits after them, and the (run, level) of each code
AC = {}
for zeros, width, pairs in (
        (0, 2, {3: (0, 1)}), (1, 2, {3: (1, 1)}), (1, 3, {4: (0, 2), 5: (2, 1)}), (2, 3, {5: (0, 3), 7: (3, 1), 6: (4, 1)}),
        (3, 3, {6: (1, 2), 7: (5, 1), 5: (6, 1), 4: (7, 1)}), (4, 3, {6: (0, 4), 4: (2, 2), 7: (8, 1), 5: (9, 1)}),
        (2, 6, {38: (0, 5), 33: (0, 6), 37: (1, 3), 36: (3, 2), 39: (10, 1), 35: (11, 1), 34: (12, 1), 32: (13, 1)}),
        (6, 4, {10: (0, 7), 12: (1, 4), 11: (2, 3), 15: (4, 2), 9: (5, 2), 14: (14, 1), 13: (15, 1), 8: (16, 1)}),
        (7, 5, dict(zip(range(31, 15, -1), ((17, 1), (6, 2), (0, 8), (3, 3), (1, 5), (18, 1), (19, 1), (0, 9), (20, 1), (21, 1), (7, 2),
                                            (2, 4), (0, 10), (4, 3), (8, 2), (0, 11))))),
        (8, 5, dict(zip(range(31, 15, -1), ((22, 1), (23, 1), (24, 1), (25, 1), (26, 1), (0, 12), (0, 13), (0, 14), (0, 15), (1, 6), (1, 7),
                                            (2, 5), (3, 4), (5, 3), (9, 2), (10, 2))))),
        (9, 5, {31 - i: (0, 16 + i) for i in range(16)}),
        (10, 5, {**{31 - i: (1, 8 + i) for i in range(7)}, **{24 - i: (0, 32 + i) for i in range(9)}}),
        (11, 5, dict(zip(range(31, 15, -1), ((27, 1), (28, 1), (29, 1), (30, 1), (31, 1), (11, 2), (12, 2), (13, 2), (14, 2), (15, 2), (16, 2),
                                             (6, 3), (1, 15), (1, 16), (1, 17), (1, 18)))))):
    for bits, pair in pairs.items():
        AC[pair] = "0" * zeros + format(bits, f"0{width}b")
END, ESCAPE = "10", "000001"
CHROMA = ["00", "01", "10", "110", "1110", "11110", "111110", "1111110", "11111110"]
LUMA = ["100", "00", "01", "101", "110", "1110", "11110", "111110", "1111110"]


@lru_cache(None)
def codes():
    """Every 17-bit window -> (length, run, level) of the code it starts with."""
    table = [None] * (1 << 17)

    def fill(code, value):
        rest = 17 - len(code)
        first = int(code, 2) << rest
        table[first:first + (1 << rest)] = [value] * (1 << rest)
    for (run, level), code in AC.items():
        fill(code + "0", (len(code) + 1, run, level))
        fill(code + "1", (len(code) + 1, run, -level))
    fill(END, (2, None, None))
    fill(ESCAPE, (6, "escape", None))
    return table


class Frame:
    """blocks[macroblock][0-5] = [dc, (run, level), ..]; the order is Cr, Cb, four Y; macroblocks run down, then right."""

    def __init__(self, data):
        self.count, magic, self.scale, version = struct.unpack_from("<4H", data)
        assert magic == 0x3800 and version == 3
        words = np.frombuffer(data, "<u2", (len(data) - 8) // 2, 8)
        self.bits = "".join(format(w, "016b") for w in words.tolist())

    def decode(self, w, h):
        self.w, self.h, table, bits, p = w, h, codes(), self.bits, 0
        before, self.blocks = [0, 0, 0], []
        for _ in range(-(-w // 16) * -(-h // 16)):
            mb = []
            for b in range(6):
                size = next((n, len(c)) for n, c in enumerate(CHROMA if b < 2 else LUMA) if bits.startswith(c, p))
                p += size[1]
                diff = 0
                if n := size[0]:
                    diff = int(bits[p:p + n], 2)
                    if bits[p] == "0":
                        diff -= (1 << n) - 1
                    p += n
                before[min(b, 2)] += diff * 4
                block = [before[min(b, 2)]]
                while True:
                    length, run, level = table[int(bits[p:p + 17], 2)]
                    p += length
                    if run is None:
                        break
                    if run == "escape":
                        run, level = int(bits[p:p + 6], 2), int(bits[p + 6:p + 16], 2)
                        level -= (level & 512) * 2
                        p += 16
                    block.append((run, level))
                mb.append(block)
            self.blocks.append(mb)
        self.tail = bits[p:p + 10]
        return self

    def encode(self):
        out, before = [], [0, 0, 0]
        for mb in self.blocks:
            for b, (dc, *pairs) in enumerate(mb):
                diff = (dc - before[min(b, 2)]) // 4
                before[min(b, 2)] = dc
                n = abs(diff).bit_length()
                out.append((CHROMA if b < 2 else LUMA)[n])
                if n:
                    out.append(format(diff if diff > 0 else diff + (1 << n) - 1, f"0{n}b"))
                for run, level in pairs:
                    if (run, abs(level)) in AC:
                        out += AC[run, abs(level)], "1" if level < 0 else "0"
                    else:
                        out += ESCAPE, format(run, "06b"), format(level & 1023, "010b")
                out.append(END)
        bits = "".join(out) + self.tail
        bits += "0" * (-len(bits) % 32)
        words = [int(bits[i:i + 16], 2) for i in range(0, len(bits), 16)]
        codes_ = sum(len(b) + 1 for mb in self.blocks for b in mb)      # each block: DC, pairs, end
        self.count = -(-codes_ // 64) * 32      # in 32-bit words, by the 128 bytes a DMA block has
        return struct.pack("<4H", self.count, 0x3800, self.scale, 3) + struct.pack(f"<{len(words)}H", *words)

    def places(self):
        """(macroblock number, x, y)"""
        return [(i, i // -(-self.h // 16) * 16, i % -(-self.h // 16) * 16) for i in range(len(self.blocks))]

    def pixels(self):
        """The whole picture as RGB, float."""
        planes = [np.zeros((-(-self.h // 16) * 16, -(-self.w // 16) * 16)) for _ in range(3)]      # Y, Cb, Cr
        coded = np.zeros((len(self.blocks), 6, 64))
        for i, mb in enumerate(self.blocks):
            for b, (dc, *pairs) in enumerate(mb):
                coded[i, b, 0], k = dc * 2, 0
                for run, level in pairs:
                    k += run + 1
                    coded[i, b, ZIGZAG[k]] = level * QUANT[ZIGZAG[k]] * self.scale / 8
        blocks = WAVE.T @ coded.reshape(-1, 6, 8, 8) @ WAVE
        for i, x, y in self.places():
            for c, plane in ((0, planes[2]), (1, planes[1])):
                plane[y:y + 16, x:x + 16] = blocks[i, c].repeat(2, 0).repeat(2, 1)
            for b in range(4):
                planes[0][y + b // 2 * 8:y + b // 2 * 8 + 8, x + b % 2 * 8:x + b % 2 * 8 + 8] = blocks[i, 2 + b]
        y, cb, cr = planes
        y = y + 128
        return np.clip(np.stack([y + 1.402 * cr, y - 0.3437 * cb - 0.7143 * cr, y + 1.772 * cb], -1), 0, 255)[:self.h, :self.w]

    def replace(self, rgb, numbers, drop=0):
        """Code these macroblocks again from a picture. drop: leave out levels up to this size in the upper half of the
        frequencies, to save room."""
        r, g, b = np.moveaxis(rgb, -1, 0)
        y = 0.299 * r + 0.587 * g + 0.114 * b
        cb, cr = (b - y) / 1.772, (r - y) / 1.402
        for i, px, py in self.places():
            if i not in numbers:
                continue
            cut = lambda plane: plane[py:py + 16, px:px + 16]
            half = lambda plane: cut(plane).reshape(8, 2, 8, 2).mean((1, 3))
            mb = [half(cr), half(cb)] + [cut(y - 128)[a:a + 8, c:c + 8] for a in (0, 8) for c in (0, 8)]
            for n, block in enumerate(mb):
                f = (WAVE @ block @ WAVE.T).reshape(-1)
                level = np.rint(f * 8 / (QUANT * self.scale)).astype(int).clip(-511, 511)
                coded, run = [int(np.clip(round(f[0] / 8), -127, 127)) * 4], 0
                for k in range(1, 64):
                    v = int(level[ZIGZAG[k]])
                    if v and not (k > 20 and abs(v) <= drop):
                        coded.append((run, v))
                        run = 0
                    else:
                        run += 1
                self.blocks[i][n] = coded


class Movie:
    """data: a bytearray of the whole STR file."""

    def __init__(self, data):
        self.data, self.sectors = data, {}
        for o in range(0, len(data), SECTOR):
            if data[o + 8:o + 12] == b"\x60\x01\x01\x80":
                self.sectors.setdefault(struct.unpack_from("<I", data, o + 16)[0], []).append(o)

    def frame(self, number):
        spots = self.sectors[number]
        w, h = struct.unpack_from("<2H", self.data, spots[0] + 24)
        return Frame(b"".join(bytes(self.data[o + HEAD:o + HEAD + PAYLOAD]) for o in spots)).decode(w, h)

    def store(self, number, coded):
        """False if the frame's sectors have no room for it."""
        spots = self.sectors[number]
        if len(coded) > len(spots) * PAYLOAD:
            return False
        body = coded.ljust(len(spots) * PAYLOAD, b"\0")
        for i, o in enumerate(spots):
            struct.pack_into("<I", self.data, o + 20, len(coded))
            self.data[o + 28:o + 36] = coded[:8]
            self.data[o + HEAD:o + HEAD + PAYLOAD] = body[i * PAYLOAD:(i + 1) * PAYLOAD]
        return True
