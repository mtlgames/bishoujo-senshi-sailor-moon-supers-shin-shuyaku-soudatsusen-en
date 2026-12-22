"""script.py: the game's text as script/*.tsv (columns: id, speaker, box, max, jp, en; `[n]` = line break).

    python -X utf8 tools/script.py extract     # ENDI.B report-card comments -> script/card.tsv (keeps the English there)

`card.tsv` is read from the game and goes back byte for byte. `movies.tsv` (dialogue drawn into the video) and
`voice.tsv` (speech; ids are `disc.speech()`'s) have no text on the disc: they are transcripts, corrected by hand."""
import struct
import sys

import disc

SCRIPT = disc.ROOT / "script"
COLUMNS = ["id", "speaker", "box", "max", "jp", "en"]
SPEAKERS = ("Tuxedo Mask", "Luna", "Artemis")
TABLE, POOL = 0xAD00, range(0x29C, 0xE00)       # ENDI.B: 81 pointers, their strings
WIDTH, SLOT = 16, 36                            # characters a line, bytes a line (padded, NUL, aligned)


def read(name):
    rows = [line.split("\t") for line in (SCRIPT / name).read_text(encoding="utf-8").splitlines()]
    assert all(len(r) == len(rows[0]) for r in rows), f"{name}: a row has the wrong number of columns"
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def write(name, rows):
    SCRIPT.mkdir(exist_ok=True)
    text = "".join("\t".join(r) + "\n" for r in [COLUMNS, *([row[c] for c in COLUMNS] for row in rows)])
    (SCRIPT / name).write_text(text, encoding="utf-8", newline="\n")


def pointers(endi):
    return [p - disc.OVERLAY for p in struct.unpack_from("<81I", endi, TABLE)]


def decode_card(endi):
    """27 comments of 3 lines, in table order. The full-width blanks that fill a line up are padding, not text."""
    text = [endi[p:endi.index(b"\0", p)].decode("cp932").rstrip("\u3000") for p in pointers(endi)]
    return ["[n]".join(text[i:i + 3]) for i in range(0, 81, 3)]


def encode_card(endi, comments):
    """endi with the comments written into the slots its pointers name."""
    out = bytearray(endi)
    text = [line for c in comments for line in c.split("[n]")]
    if len(text) != 81:
        raise ValueError(f"{len(text)} lines instead of 81: every comment has 3")
    for p, line in zip(pointers(endi), text):
        if len(line) > WIDTH:
            raise ValueError(f"over {WIDTH} characters: {line}")
        out[p:p + SLOT] = line.ljust(WIDTH, "\u3000").encode("cp932").ljust(SLOT, b"\0")
    return bytes(out)


def extract():
    done = {r["id"]: r["en"] for r in read("card.tsv")} if (SCRIPT / "card.tsv").exists() else {}
    rows = []
    for i, jp in enumerate(decode_card(disc.read("ENDI.B"))):
        key = f"card_{SPEAKERS[i // 9].split()[0].lower()}_{i % 9 + 1}"
        rows.append({"id": key, "speaker": SPEAKERS[i // 9], "box": "card", "max": "", "jp": jp, "en": done.get(key, "")})
    write("card.tsv", rows)


if __name__ == "__main__":
    if sys.argv[1:] != ["extract"]:
        sys.exit(__doc__)
    extract()
