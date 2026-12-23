"""The English text engine: what the build changes in the overlays, and that C and Python break lines the same way."""
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc
import script
import subs


@unittest.skipUnless(any((ROOT / "rom").glob("*(Track 01).bin")) and subs.GCC.is_dir(), "needs the dump in rom/ and tools/gcc-mips")
class Subs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disc.extract()
        cls.texts = subs.rows()
        cls.files = {name: subs.patch(name, cls.texts) for name in subs.MODULES}

    def test_every_text_fits(self):
        self.assertEqual(subs.lint(self.texts), [])

    def test_only_the_hooks_change_the_game(self):
        for name, new in self.files.items():
            old = disc.read(f"{name}.B")
            allowed = {a - disc.OVERLAY + i for a in subs.MODULES[name]["hooks"] for i in range(4)}
            if name == "ENDI":
                allowed |= {subs.CARD_LINE - disc.OVERLAY + i for i in range(8)} | set(script.POOL) | set(range(script.TABLE, script.TABLE + 324))
            self.assertEqual({i for i, (a, b) in enumerate(zip(old, new)) if a != b} - allowed, set(), name)

    def test_card_table_points_at_the_english(self):
        new = self.files["ENDI"]
        lines = [t for r in self.texts if r["box"] == "card" for t in r["en"].split("[n]")]
        for p, line in zip(script.pointers(new), lines, strict=True):
            self.assertEqual(new[p:new.index(b"\0", p)].decode(), line)

    def test_bank_numbers(self):
        """subs.BANKS against the overlays' own tables: 40 bytes a bank, the file name's address at +36."""
        for name, table in (("HIRO", 0x8006CE68), ("ENDI", 0x8006BB34)):
            d = disc.read(f"{name}.B")
            for i, bank in enumerate(subs.BANKS[name]):
                at = struct.unpack_from("<I", d, table - disc.OVERLAY + i * 40 + 36)[0] - disc.OVERLAY
                self.assertEqual(d[at:d.index(b"\0", at)].decode(), f"\\SN\\{bank}.M;1")

    def test_every_spoken_line_is_in_the_game_once(self):
        for name, banks in subs.BANKS.items():
            new = self.files[name]
            for r in self.texts:
                if r["id"].split("_")[0] in banks:
                    self.assertEqual(new.count(r["en"].replace("[n]", "\n").encode() + b"\0"), 1, r["id"])

    def test_durations(self):
        self.assertEqual({k: round(v, 2) for k, v in disc.durations("07").items()},
                         {k: round(v[0], 2) for k, v in disc.speech("07").items()})

    @unittest.skipUnless(importlib.util.find_spec("unicorn"), "needs unicorn")
    def test_c_wraps_like_python(self):
        import unicorn
        from unicorn import mips_const as reg
        code, symbols = subs.compile_module("HIRO", self.texts)
        cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        ram = 0x1FFFFF      # code runs at 0x80000000 + n, unicorn's memory calls want n
        cpu.mem_map(0, 0x200000)
        cpu.mem_write(subs.MODULES["HIRO"]["base"] & ram, code)
        text, px, stop = 0x80010000, 0x80020000, 0x80030000
        samples = [r["en"] for r in self.texts] + ["a", "two  spaces here", "one[n]two[n]three", "x" * 60 + " y", "end "]
        for w in (172, 304):
            for s in samples:
                raw, got = s.replace("[n]", "\n").encode() + b"\0", []
                cpu.mem_write(text & ram, raw)
                at = 0
                while raw[at]:
                    for r, v in ((reg.UC_MIPS_REG_4, text + at), (reg.UC_MIPS_REG_5, w), (reg.UC_MIPS_REG_6, px),
                                 (reg.UC_MIPS_REG_29, 0x80040000), (reg.UC_MIPS_REG_31, stop)):
                        cpu.reg_write(r, v)
                    cpu.emu_start(symbols["fit"], stop)
                    n = cpu.reg_read(reg.UC_MIPS_REG_2)
                    line = raw[at:at + n].decode()
                    self.assertEqual(struct.unpack("<i", cpu.mem_read(px & ram, 4))[0], subs.width(line))
                    got.append(line)
                    at += n
                    at += raw[at] != 0
                self.assertEqual(got, [x for x in subs.wrap(s, w)][:len(got)], s)
                self.assertLessEqual(len(subs.wrap(s, w)) - len(got), s.endswith(" "))
                if s.endswith(" "):     # Python counts the empty line behind it
                    continue
                for r, v in ((reg.UC_MIPS_REG_4, text), (reg.UC_MIPS_REG_5, w), (reg.UC_MIPS_REG_29, 0x80040000), (reg.UC_MIPS_REG_31, stop)):
                    cpu.reg_write(r, v)
                cpu.emu_start(symbols["narrow"], stop)
                self.assertEqual(cpu.reg_read(reg.UC_MIPS_REG_2), subs.narrow(s, w), s)

    def test_no_lone_word_at_the_end(self):
        """Balanced lines never take more room, and a last line of one word is left only where nothing better fits."""
        for r in self.texts:
            for g in subs.groups(r):
                if g != "card":
                    w = subs.BOXES[g][2]
                    lines = subs.balanced(r["en"], w)
                    self.assertEqual(len(lines), len(subs.wrap(r["en"], w)), r["id"])
                    self.assertLessEqual(max(map(subs.width, lines)), w, r["id"])
        self.assertEqual(subs.balanced("It's not over yet! I can't go relaxing now!", 172), ["It's not over yet!", "I can't go relaxing now!"])
        self.assertEqual(subs.balanced("This, too, was destined to be.", 172), ["This, too, was", "destined to be."])
        self.assertEqual(subs.balanced("I got burned, but I won, so who cares?", 172), ["I got burned, but","I won, so who cares?"])


if __name__ == "__main__":
    unittest.main()
