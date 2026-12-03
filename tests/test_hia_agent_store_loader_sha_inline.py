"""Finite full-state equivalence for the Store loader's guarded SHA branch.

The ordinary loader's exact original source is reconstructed from the retained
fallback. No Store request or persistent namespace is opened by these tests.
Native filtering, complete module custody and timing are independent gates.
"""
from hashlib import sha256
from pathlib import Path
import re
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools import generate_hia_agent_store_loader_sha_inline as author

ROOT = Path(__file__).resolve().parents[1]


def pattern(size, seed=91):
    return bytes((i * 131 + seed) & 255 for i in range(size))


def invoke(program, name, raw, *args):
    owner = _Owner(1, bytearray(raw))
    machine = _Machine(program, 2_000_000, 32 << 20, None, 128)
    try:
        result = machine.invoke(machine.functions[name], [_View(owner, True), *args])
        outcome = ("returned", tuple(result))
    except HIAProgramTrap as error:
        outcome = ("trapped", error.code)
    return outcome, bytes(owner.data)


def compression_cases():
    cases = []
    for base in (0, 1, 7, 8, 31, 128):
        for extra in (0, 37):
            cases.append((f"complete-{base}-{extra}", pattern(base + 1184 + extra, 17 + base), base))
    for extent in (0, 1, 511, 512, 1023, 1024, 1080, 1087, 1088,
                   1111, 1112, 1113, 1115, 1175, 1176, 1183):
        for base in (0, 7):
            cases.append((f"short-{base}-{extent}", pattern(base + extent), base))
    for base in ((1 << 64) - 1, (1 << 64) - 512, (1 << 64) - 1024,
                 (1 << 64) - 1112, (1 << 64) - 1176, 4097):
        cases.append((f"wrapped-{base}", pattern(4096, 0xa3), base))
    return cases


class StoreLoaderShaInlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = author.original_source(author.LOADER.read_text())
        cls.candidate = author.render(cls.original)
        cls.old = assemble_program(cls.original)
        cls.new = assemble_program(cls.candidate)

    def compare(self, name, raw, *args):
        old = invoke(self.old, name, raw, *args)
        new = invoke(self.new, name, raw, *args)
        self.assertEqual(old, new)
        return old

    def test_exact_original_inverse_and_only_compression_body_changes(self):
        self.assertEqual(sha256(self.original.encode()).hexdigest(), author.ORIGINAL_SHA256)
        self.assertEqual(author.original_source(self.candidate), self.original)
        self.assertEqual(author.render(self.candidate), self.candidate)
        old, new = self.old.as_dict(), self.new.as_dict()
        self.assertEqual(len(old["functions"]), 29)
        self.assertEqual(len(new["functions"]), 29)
        self.assertEqual([f for f in old["functions"] if f["name"] != "f23"],
                         [f for f in new["functions"] if f["name"] != "f23"])
        self.assertEqual(len(next(f for f in new["functions"] if f["name"] == "f23")["blocks"]), 26)
        expected = dict(old)
        expected["schema"] = new["schema"]
        expected["functions"] = new["functions"]
        self.assertEqual(expected, new)

    def test_guard_and_fallback_tampering_refused(self):
        mutations = (
            self.candidate.replace('{"value":1184}', '{"value":1176}', 1),
            self.candidate.replace("compare.le(v1,v3)", "compare.lt(v1,v3)", 1),
            self.candidate.replace("block b100(v32:mutbuf,v33:u64)\n  v34:u64 = const() {\"value\":0}",
                                   "block b100(v32:mutbuf,v33:u64)\n  v34:u64 = const() {\"value\":1}", 1),
            self.candidate.replace("owned_insert_module_loader", "unbound_loader", 1),
            self.original.replace("owned_insert_module_loader", "unbound_loader", 1),
        )
        for index, bad in enumerate(mutations):
            with self.subTest(index=index):
                self.assertNotIn(bad, (self.original, self.candidate))
                with self.assertRaises(ValueError):
                    author.render(bad)

    def test_fast_branch_is_rederived_and_original_four_byte_reads_stay(self):
        bad = self.candidate.replace("buffer.load.u64.le", "buffer.load.u64.be", 1)
        self.assertNotEqual(bad, self.candidate)
        self.assertEqual(author.render(bad), self.candidate)
        _, _, body = author.span(self.original)
        old_body = body[len(author.HEADER):-len("end\n")]
        _, _, fresh = author.span(self.candidate)
        fast = fresh[fresh.index("block b200("):-len("end\n")]
        restored = author.rename(fast, -author.FAST_VALUE, -author.FAST_BLOCK)
        # Every ordinary byte load/cast/shift remains at its original relative
        # position. Only the inventoried full-width leaf calls are replaced.
        byte_reads = lambda s: [l for l in s.splitlines() if " = buffer.load(" in l]
        self.assertEqual(byte_reads(restored), byte_reads(old_body))
        self.assertEqual(fast.count("buffer.load.u64.le"), 17)
        self.assertEqual(fast.count("buffer.store.u64.le"), 10)
        self.assertFalse(author.CALL.search(fast))

    def test_full_compression_extent_and_every_backing_byte(self):
        for name, raw, base in compression_cases():
            if not name.startswith("complete-"):
                continue
            with self.subTest(name=name):
                outcome, result = self.compare("f23", raw, base)
                self.assertEqual(outcome, ("returned", (0,)))
                self.assertEqual(result[:base], raw[:base])
                self.assertEqual(result[base + 1184:], raw[base + 1184:])

    def test_short_and_wrapped_offsets_keep_prefix_writes_and_traps(self):
        observed = set()
        for name, raw, base in compression_cases():
            if name.startswith("complete-"):
                continue
            with self.subTest(name=name):
                outcome, result = self.compare("f23", raw, base)
                observed.add(outcome[0])
                self.assertEqual(len(result), len(raw))
        self.assertEqual(observed, {"returned", "trapped"})

    def test_original_leaf_partial_store_behavior_is_preserved(self):
        value = 0x8877665544332211
        for length in range(10):
            with self.subTest(length=length):
                raw = b"\xa5" * length
                outcome, result = self.compare("f26", raw, 0, value)
                self.assertEqual(result[:min(8, length)], value.to_bytes(8, "little")[:min(8, length)])
                self.assertEqual(outcome[0], "returned" if length >= 8 else "trapped")
                self.assertEqual(result[8:], raw[8:])

    def test_standard_sha_padding_and_split_updates_match_full_state(self):
        lengths = (0, 1, 7, 55, 56, 63, 64, 65, 119, 120, 127, 128, 129, 255, 511)
        for index, length in enumerate(lengths):
            with self.subTest(length=length):
                base = index % 8
                payload = pattern(length, 37)
                state = bytearray(pattern(8192, 0xcb))
                state[4096:4096 + length] = payload
                outcome, state = self.compare("f20", bytes(state), base)
                self.assertEqual(outcome, ("returned", (0,)))
                cuts = sorted(set((0, min(7, length), min(64, length), length)))
                for left, right in zip(cuts, cuts[1:]):
                    outcome, state = self.compare("f27", state, base, 4096 + left, right - left)
                    self.assertEqual(outcome, ("returned", (0,)))
                outcome, state = self.compare("f22", state, base)
                self.assertEqual(outcome, ("returned", (0,)))
                self.assertEqual(state[base + 2368:base + 2400], sha256(payload).digest())
                self.assertEqual(state[4096:4096 + length], payload)

    def test_overlapping_stream_input_preserves_actual_read_write_order(self):
        for input_offset in (0, 512, 1024, 1112, 1176):
            with self.subTest(input_offset=input_offset):
                _, state = self.compare("f20", pattern(4096, 0x71), 0)
                outcome, state = self.compare("f27", state, 0, input_offset, 129)
                self.assertEqual(outcome, ("returned", (0,)))
                outcome, state = self.compare("f22", state, 0)
                self.assertEqual(outcome, ("returned", (0,)))


if __name__ == "__main__":
    unittest.main()
