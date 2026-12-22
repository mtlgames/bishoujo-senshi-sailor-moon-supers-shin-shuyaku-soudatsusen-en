"""disc.py: the original disc's data track as files, plus the game's own formats (docs/re/).

    python -X utf8 tools/disc.py extract            # Track 01 -> work/disc/files + work/disc/disc.xml (once)
    python -X utf8 tools/disc.py tims [FILE..]      # list every TIM image (default: every TIM file on the disc)
    python -X utf8 tools/disc.py render OUTDIR FILE..   # the same, as PNGs
    python -X utf8 tools/disc.py voices SN/091.M OUTDIR # the bank's spoken lines as wavs
"""
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / "work/disc/files"
OVERLAY = 0x80061000        # every root .B overlay loads here
FACE_SLOT = 11816           # DM/SF .E/.V/.S: one LZSS-packed TIM per slot
ADPCM = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))


def extract():
    if not (FILES / "ENDI.B").is_file():
        track = next((ROOT / "rom").glob("*(Track 01).bin"))
        exe = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso*"))
        FILES.mkdir(parents=True, exist_ok=True)
        # relative -x: dumpsxiso writes it into disc.xml as is
        r = subprocess.run([exe, track, "-x", "work/disc/files", "-s", "work/disc/disc.xml"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode or not (FILES / "ENDI.B").is_file():
            sys.exit(f"dumpsxiso failed ({r.returncode}): {r.stdout[-500:]}{r.stderr[-500:]}")
    return FILES


def read(name):
    return (extract() / name).read_bytes()


def unlzss(d, pos=0, limit=1 << 20):
    """Okumura LZSS: 4 KB zeroed ring from 0xFEE, flag bits LSB first (1 = literal), 12-bit position + 4-bit length."""
    ring, r, out = bytearray(4096), 0xFEE, bytearray()
    while pos < len(d) and len(out) < limit:
        flags = d[pos]
        pos += 1
        for bit in range(8):
            if pos >= len(d) or len(out) >= limit:
                break
            if flags >> bit & 1:
                run = d[pos:pos + 1]
                pos += 1
                for c in run:
                    out.append(c)
                    ring[r] = c
                    r = r + 1 & 4095
            else:
                if pos + 1 >= len(d):
                    return bytes(out)
                p, n = d[pos] | (d[pos + 1] & 0xF0) << 4, (d[pos + 1] & 15) + 3
                pos += 2
                for k in range(n):
                    c = ring[p + k & 4095]
                    out.append(c)
                    ring[r] = c
                    r = r + 1 & 4095
    return bytes(out[:limit])


def tims(d):
    """Yield (offset, bpp, x, y, width, height, clut words or None, pixel bytes, end) for each TIM in d."""
    o = 0
    while (s := d.find(b"\x10\0\0\0", o)) >= 0:
        o = s + 4
        if s + 20 > len(d):
            return
        flag, = struct.unpack_from("<I", d, s + 4)
        if flag & ~0xB or flag & 7 > 3:
            continue
        q, clut = s + 8, None
        if flag & 8:
            n, cx, cy, cw, ch = struct.unpack_from("<I4H", d, q)
            if n != 12 + cw * ch * 2 or q + n > len(d) - 12:
                continue
            clut = struct.unpack_from(f"<{cw * ch}H", d, q + 12)
            q += n
        n, x, y, w, h = struct.unpack_from("<I4H", d, q)
        if n != 12 + w * h * 2 or not w * h or q + n > len(d):
            continue
        bpp = (4, 8, 16, 24)[flag & 7]
        o = q + n
        yield s, bpp, x, y, w * 16 // bpp, h, clut, d[q + 12:q + n], o


def png(tim, path):
    from PIL import Image
    _, bpp, _, _, w, h, clut, px, _ = tim
    rgb = lambda c: bytes(((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3))
    if bpp == 16:
        data = b"".join(map(rgb, struct.unpack(f"<{w * h}H", px)))
    else:
        idx = px if bpp == 8 else bytes(n for b in px for n in (b & 15, b >> 4))
        pal = [rgb(c) for c in clut or [i * 0x421 for i in range(32)] * 8]
        data = b"".join(pal[i] if i < len(pal) else b"\0\0\0" for i in idx)
    Image.frombytes("RGB", (w, h), data).save(path)


def faces(d):
    """DM/SF portraits: (slot number, TIM bytes) for each used slot."""
    for k in range(len(d) // FACE_SLOT):
        slot = d[k * FACE_SLOT:(k + 1) * FACE_SLOT]
        if any(slot):
            yield k, unlzss(slot, limit=24000)


def comments():
    """ENDI.B report card: 3 speakers x 9 comments x 3 lines, in the game's own order."""
    d = read("ENDI.B")
    ptr = struct.unpack_from("<81I", d, 0xAD00)
    text = [d[p - OVERLAY:d.index(b"\0", p - OVERLAY)].decode("cp932") for p in ptr]
    return [[text[(s * 9 + c) * 3:(s * 9 + c) * 3 + 3] for c in range(9)] for s in range(3)]


def vab(d):
    """The SN/*.M sample bank: [(playback rate, ADPCM bytes)]. The bodies end exactly at the end of the file."""
    v = d.index(b"pBAV")
    progs, _, vags = struct.unpack_from("<3H", d, v + 18)
    head = v + 32 + 16 * 128
    size = [n * 8 for n in struct.unpack_from("<256H", d, head + 512 * progs)]
    rate = {}
    for q in range(head, head + 512 * progs, 32):
        key = d[q + 6] if d[q + 6] == d[q + 7] else 60      # speech answers one key, effects a range
        rate.setdefault(struct.unpack_from("<H", d, q + 22)[0], round(44100 * 2 ** ((key - d[q + 4]) / 12)))
    o, out = len(d) - sum(size), []
    for i in range(1, vags + 1):
        out.append((rate[i], d[o:o + size[i]]))
        o += size[i]
    return out


def lines(d):
    """A bank's sequences: for each (SEP group, number in it) its notes [(start in seconds, vab sample number)].
    One sequence is one spoken line; programs whose sample answers many keys are effects."""
    v = d.index(b"pBAV")
    progs, = struct.unpack_from("<H", d, v + 18)
    tones = {}
    for q in range(v + 32 + 16 * 128, v + 32 + 16 * 128 + 512 * progs, 32):
        vag, = struct.unpack_from("<H", d, q + 22)
        if vag:
            for key in range(d[q + 6], d[q + 7] + 1):
                tones[(q - v - 32 - 16 * 128) // 512, key] = vag
    group, o, out = -1, 0, {}
    while o < v:
        if d[o:o + 4] == b"pQES":
            group, o = group + 1, o + 6
        if o + 13 > v or d[o + 2:o + 4] != b"\x01\xe0":     # 480 ticks a beat in every sequence; else padding
            o += 1
            continue
        number, ppqn = struct.unpack_from(">2H", d, o)
        tempo, size = int.from_bytes(d[o + 4:o + 7]), int.from_bytes(d[o + 9:o + 13])
        p = o + 13
        o = end = p + size
        ticks, status, prog, notes = 0, 0, 0, []
        while p < end:
            delta = 0
            while True:
                delta = delta << 7 | d[p] & 127
                p += 1
                if d[p - 1] < 128:
                    break
            ticks += delta
            if d[p] & 128:
                status = d[p]
                p += 1
            if status == 0xFF:
                break
            if status >> 4 == 0xC:
                prog = d[p]
                p += 1
                continue
            if status >> 4 == 9 and d[p + 1]:
                notes.append((ticks * tempo / ppqn / 1e6, tones[prog, d[p]]))
            p += 2
        out[group, number] = notes
    return out


def spoken(d):
    """lines() without the jingles: one effect played several times, for a menu or an empty slot."""
    return {k: notes for k, notes in lines(d).items() if len({v for _, v in notes}) == len(notes)}


def durations(bank):
    """{line id: seconds} of a bank's spoken lines; speech() without decoding the audio."""
    d = read(f"SN/{bank}.M")
    samples = vab(d)
    return {f"{bank}_{g}_{n:02}": max(start + len(samples[v - 1][1]) // 16 * 28 / samples[v - 1][0] for start, v in notes)
            for (g, n), notes in spoken(d).items()}


def pcm(adpcm):
    out, a, b = [], 0, 0
    for i in range(0, len(adpcm) - 15, 16):
        shift, (f0, f1) = min(adpcm[i] & 15, 12), ADPCM[min(adpcm[i] >> 4, 4)]
        for k in range(28):
            n = adpcm[i + 2 + k // 2] >> 4 * (k & 1) & 15
            s = ((n ^ 8) - 8 << 12 >> shift) + (a * f0 + b * f1 + 32 >> 6)
            a, b = max(-32768, min(32767, s)), a
            out.append(a)
    return struct.pack(f"<{len(out)}h", *out)


def speech(bank):
    """{line id: (seconds, sample numbers, 22050 Hz 16-bit audio)} of a bank's spoken lines, timed as the game plays them."""
    import numpy as np
    d = read(f"SN/{bank}.M")
    samples, out = vab(d), {}
    for (group, number), notes in spoken(d).items():
        mix = np.zeros(0)
        for start, v in notes:
            rate, adpcm = samples[v - 1]
            x = np.frombuffer(pcm(adpcm), "<i2")
            n, at = len(x) * 22050 // rate, round(start * 22050)
            mix = np.concatenate([mix, np.zeros(max(0, at + n - len(mix)))])
            mix[at:at + n] += np.interp(np.arange(n) * rate / 22050, np.arange(len(x)), x)
        out[f"{bank}_{group}_{number:02}"] = (len(mix) / 22050, [v for _, v in notes], mix.clip(-32768, 32767).astype("<i2").tobytes())
    return out


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "extract":
        print(extract())
    elif cmd in ("tims", "render"):
        out = Path(args.pop(0)) if cmd == "render" else None
        if out:
            out.mkdir(parents=True, exist_ok=True)
        root = extract()
        names = args or sorted(p.relative_to(root).as_posix() for p in [*root.glob("DM/*.M"), *root.glob("DM/TI/*"), *root.glob("BG/*.TIM")])
        for name in names:
            for t in tims(read(name)):
                print(f"{name}\t{t[0]:#x}\t{t[1]}bpp\t{t[4]}x{t[5]}\tvram {t[2]},{t[3]}\tclut {len(t[6]) if t[6] else 0}\tend {t[8]:#x}")
                if out and t[1] < 24:
                    png(t, out / f"{name.replace('/', '_')}_{t[0]:x}.png")
    elif cmd == "voices":
        out = Path(args[1])
        out.mkdir(parents=True, exist_ok=True)
        for name, (seconds, _, audio) in speech(Path(args[0]).stem).items():
            with wave.open(str(out / f"{name}.wav"), "wb") as w:
                w.setparams((1, 2, 22050, 0, "NONE", ""))
                w.writeframes(audio)
    else:
        sys.exit(__doc__)
