"""mips.py: compact listings of the game's code, with lui pairs resolved to addresses (the skill's disasm.py leaves them split).

    python -X utf8 tools/mips.py fn ENDI 80067998 [MAX]     # one function (to its last jr $ra), or MAX instructions
    python -X utf8 tools/mips.py refs 8005E400 [80005E410]  # who reads, writes or calls an address (range), every overlay
MODULE is EXE or an overlay name (GAME, HIRO, ENDI, ...); its code may call or read the EXE.
"""
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

from capstone import CS_ARCH_MIPS, CS_MODE_MIPS32, Cs

from disc import OVERLAY, ROOT, read

INDEX = ROOT / "work/dis/refs.txt"
MODULES = ("EXE", "GAME", "TITLE", "SOUND", "LOAD", "TITL", "HIRO", "VS2P", "VSCO", "TRAN", "OPTI", "ENDI")
CS = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32)


def load(name):
    """(base address, code bytes)"""
    return (0x80010000, read("SLPS_002.60")[0x800:]) if name == "EXE" else (OVERLAY, read(name + ".B"))


def lines(base, code, start, count):
    """Yield (address, text, resolved address or None, mnemonic). hi holds each register's known constant."""
    hi = {}
    for a in range(start, min(start + 4 * count, base + len(code) & ~3), 4):
        raw = code[a - base:a - base + 4]
        i = next(CS.disasm(raw, a), None)
        if i is None:
            yield a, f".word {struct.unpack('<I', raw)[0]:08x}", None, ""
            hi.clear()
            continue
        op = i.op_str.replace("$", "").split(", ")
        ref = None
        if i.mnemonic == "lui":
            hi[op[0]] = int(op[1], 0) << 16
        elif i.mnemonic in ("addiu", "ori") and op[1] in hi:
            ref = hi[op[1]] + int(op[2], 0) & 0xFFFFFFFF
            hi[op[0]] = ref
        elif "(" in op[-1]:
            off, reg = op[-1][:-1].split("(")
            if reg in hi:
                ref = hi[reg] + int(off or "0", 0) & 0xFFFFFFFF
            if i.mnemonic[0] == "l":
                hi.pop(op[0], None)
        elif i.mnemonic == "addu" and (op[1] in hi) != (op[2] in hi):
            hi[op[0]] = hi.get(op[1], hi.get(op[2]))    # table base + index
        elif i.mnemonic[0] in "bj":
            if i.mnemonic in ("jal", "j"):
                ref = int(op[0], 0)
        elif op[0] in hi:
            del hi[op[0]]
        if i.mnemonic == "jal":
            pass    # the delay slot may still use a pair
        yield a, f"{i.mnemonic} {i.op_str.replace('$', '')}", ref, i.mnemonic


def function(name, start, count=None):
    base, code = load(name)
    far = start
    for a, text, ref, m in lines(base, code, start, count or 4000):
        print(f"{a & 0xFFFFFF:06x} {text}" + (f" ={ref:08x}" if ref is not None and m not in ("jal", "j") else ""))
        if m[:1] == "b" and m != "break":
            far = max(far, int(text.split(", ")[-1].split()[-1], 0))
        if not count and text == "jr ra" and a >= far:
            break


def scan(name):
    base, code = load(name)
    return [f"{ref:08x} {name} {a:08x} {text}\n" for a, text, ref, _ in lines(base, code, base, len(code) // 4) if ref is not None]


def refs(lo, hi):
    """From an index of the original disc's code, built on first use (delete it after changing lines())."""
    if not INDEX.is_file():
        read("ENDI.B")      # extract once, before the workers need the files
        with ProcessPoolExecutor(4) as pool:
            found = [line for part in pool.map(scan, MODULES) for line in part]
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        INDEX.write_text("".join(found), encoding="utf-8")
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        if lo <= int(line[:8], 16) < hi:
            print(line)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["fn"]:
        function(a[1], int(a[2], 16), int(a[3]) if a[3:] else None)
    elif a[:1] == ["refs"]:
        lo = int(a[1], 16)
        refs(lo, int(a[2], 16) if a[2:] else lo + 1)
    else:
        sys.exit(__doc__)
