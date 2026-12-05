"""Finite source-driven token-read controls; no native or cold qualification.

SOURCE_BYTES is an optional complete immutable Git-byte fixture for a bounded
in-memory test worker. The normal test path performs the existing filesystem
source reads. The memory path verifies the same complete dependency OIDs and
the exact candidate author; it does not claim filesystem or native admission.
"""
from __future__ import annotations
import ast
import copy
import os
from pathlib import Path
import struct
import unittest

from tools import hia_cold_archive_lz_word as author
from tools import hia_cold_archive_payload as payload
from tools import hia_cold_archive_payload_readback as control

ROOT = Path(__file__).resolve().parents[1]
SOURCE_BYTES = None
CANDIDATE_AUTHOR_GIT = "b68a8f9fca2a69b9e6ed68b082785dde0a71d298"


def source_pair():
    if SOURCE_BYTES is None:
        inputs, original, candidate = control.bound_sources(ROOT)
    else:
        inputs = dict(SOURCE_BYTES)
        for name, oid in {**control.DEPENDENCIES, control.ORIGINAL: control.ORIGINAL_PIN}.items():
            control.require(control.pin(inputs[name])["git_blob"] == oid, "complete memory fixture " + name)
        control.require(control.pin(inputs[control.AUTHOR])["git_blob"] == CANDIDATE_AUTHOR_GIT,
                        "complete candidate author fixture")
        original = control.policy_source(inputs[control.ORIGINAL], inputs)
        candidate = control.policy_source(inputs[control.AUTHOR], inputs)
    return payload.specialize_archive_payload(original), candidate


def frame(body, size, *, mode=2, magic=b"HIAQAZ02"):
    return struct.pack("<8s3Q", magic, size, len(body), mode) + body


def literal(raw):
    return struct.pack("<BH", 0, len(raw)) + raw


def match(amount, distance):
    return struct.pack("<BHH", 1, amount, distance)


class ObservedWorkspace(control.Workspace):
    def __init__(self, source):
        self.encoded_end = None
        self.input_calls = []
        super().__init__(source)

    def _range(self, buffer, at, count, *, write=False):
        super()._range(buffer, at, count, write=write)
        if (not write and buffer is self.state and self.encoded_end is not None
                and control.ENCODED <= at < control.ENCODED + 65536):
            control.require(at + count <= control.ENCODED + 65536,
                            "unchanged original private encoded workspace bound")

    def word(self, buffer, at):
        if buffer is self.state and self.encoded_end is not None and control.ENCODED <= at < self.encoded_end:
            self.input_calls.append(("word", at, 8))
        return super().word(buffer, at)

    def byte(self, buffer, at):
        if buffer is self.state and self.encoded_end is not None and control.ENCODED <= at < self.encoded_end:
            self.input_calls.append(("byte", at, 1))
        return super().byte(buffer, at)

    def load(self, raw):
        self.encoded_end = control.ENCODED + len(raw)
        self.input_calls = []
        super().load(raw)

    def token_calls(self, kind):
        return [row for row in self.input_calls if row[0] == kind and row[1] >= control.ENCODED + 32]


class ColdArchiveLZWordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.after = source_pair()

    def pair(self):
        return ObservedWorkspace(self.before), ObservedWorkspace(self.after)

    def equivalent(self, encoded, remaining, expected):
        old, new = self.pair()
        for item in (old, new):
            item.set_word(2056, remaining)
        a = old.decode(encoded, candidate=True)
        b = new.decode(encoded, candidate=True)
        self.assertEqual((a, b), (expected, expected))
        self.assertEqual(bytes(old.state), bytes(new.state))
        self.assertEqual(bytes(old.output), bytes(new.output))
        self.assertEqual((old.decoded_reads, old.decoded_writes),
                         (new.decoded_reads, new.decoded_writes))
        # Every new read must occur in the original ordered read sequence.
        # Wide reuse removes one read; old private tail reads are preserved.
        cursor = iter(old.input_calls)
        for current in new.input_calls:
            self.assertTrue(any(prior == current for prior in cursor), current)
        return old, new

    def test_complete_function_inverse_and_other_definitions_unchanged(self):
        old = {node.name: node for node in ast.parse(self.before).body}
        new = {node.name: node for node in ast.parse(self.after).body}
        self.assertEqual(set(old), set(new))
        for name in old:
            if name != "archive_unpack_chunk":
                self.assertEqual(ast.dump(old[name]), ast.dump(new[name]), name)
        restored = copy.deepcopy(new["archive_unpack_chunk"])
        loop, = [node for node in restored.body if isinstance(node, ast.While)]
        choice, = [node for node in loop.body if isinstance(node, ast.If)
                   and ast.dump(node.test) == ast.dump(ast.parse("token == 0", mode="eval").body)]
        author._replace_once(choice.orelse, ast.parse(author.WORD_DISTANCE_READ).body,
                             ast.parse(author.DISTANCE_READ).body)
        self.assertEqual(ast.dump(restored), ast.dump(old["archive_unpack_chunk"]))
        self.assertEqual(ast.dump(old["archive_unpack_chunk"]),
                         ast.dump(ast.parse(author.BASELINE_VALIDATOR).body[0]))

    def test_original_gate_order_and_failure_returns_are_identical(self):
        def guards(source):
            node = next(n for n in ast.parse(source).body if n.name == "archive_unpack_chunk")
            return [(ast.dump(x.test), ast.dump(x.body[0])) for x in ast.walk(node)
                    if isinstance(x, ast.If) and len(x.body) == 1
                    and isinstance(x.body[0], ast.Return) and isinstance(x.body[0].value, ast.Constant)
                    and x.body[0].value.value == 0]
        self.assertEqual(guards(self.before), guards(self.after))
        for text in ("deadline", "admission", "journal_bytes", "hashing", "sealing", "archiving",
                     "inventory", "transfer", "unpack_chunk", "unpack_chunk_rle", "chunk_fingerprint"):
            self.assertIn(text, self.before)
            self.assertIn(text, self.after)

    def test_transform_refuses_changed_validator_entry_duplicate_or_repeat(self):
        for old, new in (("get(w, 2056) < size", "get(w, 2056) <= size"),
                         ("distance > out", "distance >= out"),
                         ("amount < 8", "amount < 7"),
                         ("length(w) != 4194304", "length(w) != 8388608")):
            self.assertIn(old, self.before)
            with self.subTest(old=old), self.assertRaises(ValueError):
                author.specialize_archive_lz_word(self.before.replace(old, new))
        with self.assertRaises(ValueError):
            author.specialize_archive_lz_word(self.after)
        with self.assertRaises(ValueError):
            author.specialize_archive_lz_word(self.before + "\n" + author.BASELINE_VALIDATOR)

    def test_wide_tokens_use_one_word_and_tail_uses_original_bytes(self):
        # A meaningful before/after operation-count control; no wall-time claim.
        selected = self.before if os.environ.get("HIA_ARCHIVE_LZ_WORD_CONTROL_USE_BASELINE") == "1" else self.after
        item = ObservedWorkspace(selected)
        raw = frame(literal(b"ABCDEFGH") + match(248, 8) + literal(b"TAIL"), 260)
        item.set_word(2056, 260)
        self.assertEqual(item.decode(raw, candidate=True), 260)
        self.assertEqual(len(item.token_calls("word")), 3)
        self.assertEqual(len(item.token_calls("byte")), 0)
        self.assertEqual(item.decoded_reads, 0)
        self.assertEqual(item.decoded_writes, 0)

    def test_literals_keep_original_single_word_read_including_old_tail(self):
        for size in (1, 2, 3, 4, 5, 6, 7, 8, 17, 253, 256):
            raw = frame(literal(bytes(range(256))[:size]), size)
            with self.subTest(size=size):
                old, new = self.equivalent(raw, size, size)
                self.assertEqual(old.input_calls, new.input_calls)
                self.assertEqual(len(old.token_calls("word")), 1)
                self.assertEqual(len(new.token_calls("byte")), 0)

    def test_match_remaining_five_bytes_keeps_both_original_tail_words(self):
        for distance in (1, 7, 8, 17, 255):
            seed = bytes(range(256))[:distance]
            raw = frame(literal(seed) + match(257, distance), distance + 257)
            with self.subTest(distance=distance):
                old, new = self.equivalent(raw, distance + 257, distance + 257)
                tail = control.ENCODED + len(raw) - 5
                self.assertEqual(old.input_calls, new.input_calls)
                self.assertEqual([row for row in new.token_calls("word") if row[1] >= tail],
                                 [("word", tail, 8), ("word", tail + 3, 8)])
                self.assertEqual(new.token_calls("byte"), [])

    def test_unaligned_wide_match_masks_high_amount_and_distance_bytes(self):
        for distance in (1, 2, 7, 8, 17, 255, 256, 257, 4097, 60000):
            seed = (bytes(range(256)) * ((distance + 255) // 256))[:distance]
            amount = 257 if distance < 60000 else 8
            size = distance + amount + 5
            raw = frame(literal(seed) + match(amount, distance) + literal(b"TAIL!"), size)
            with self.subTest(distance=distance):
                old, new = self.equivalent(raw, size, size)
                match_at = control.ENCODED + 32 + 3 + distance
                self.assertIn(("word", match_at, 8), new.token_calls("word"))
                self.assertIn(("word", match_at + 3, 8), old.token_calls("word"))
                self.assertNotIn(("word", match_at + 3, 8), new.token_calls("word"))

    def test_size_threshold_minus_one_equal_plus_one_keeps_fallback(self):
        raw = frame(literal(b"ABCDEFGH") + match(48, 8) + literal(b"12345678"), 64)
        for remaining in (63, 64, 65):
            with self.subTest(remaining=remaining):
                old, new = self.equivalent(raw, remaining, 64)
                if remaining < 64:
                    self.assertEqual(old.input_calls, new.input_calls)
                    self.assertGreater(new.decoded_writes, 0)
                else:
                    self.assertEqual(new.decoded_writes, 0)

    def test_raw_and_rle_paths_are_unchanged(self):
        cases = [frame(b"12345678", 8, mode=0),
                 frame(struct.pack("<QQ", 17, 0x0807060504030201), 64, mode=1)]
        for raw in cases:
            size = struct.unpack_from("<Q", raw, 8)[0]
            for remaining in (size - 1, size, size + 1):
                with self.subTest(mode=raw[24], remaining=remaining):
                    old, new = self.equivalent(raw, remaining, size)
                    self.assertEqual(old.input_calls, new.input_calls)

    def test_all_original_lz_token_rejections_in_wide_and_tail_paths(self):
        prefix = literal(b"ABCDEFGH")
        malformed = [
            b"\0", b"\0\0", struct.pack("<BH", 0, 0), struct.pack("<BH", 2, 8),
            struct.pack("<BH", 0, 65535) + b"short",
            match(8, 0), match(8, 65535), match(7, 1),
            struct.pack("<BH", 1, 8) + b"\x01",
            match(65535, 1), literal(b"X") + b"\xff",
        ]
        for suffix in (b"", b"\xa5" * 8):
            for index, body in enumerate(malformed):
                raw = frame(prefix + body + suffix, 64)
                with self.subTest(index=index, suffix=len(suffix)):
                    self.equivalent(raw, 64, 0)

    def test_invalid_header_checks_precede_wide_token_access(self):
        valid = frame(literal(b"ABCDEFGH"), 8)
        cases = [valid[:count] for count in (0, 1, 8, 31, 32)]
        for offset, value in ((0, 0), (8, 0), (8, 65505), (16, 0), (16, 65535), (24, 3)):
            raw = bytearray(valid)
            struct.pack_into("<Q", raw, offset, value)
            cases.append(bytes(raw))
        cases.append(frame(literal(b"ABCDEFGH"), 8, magic=b"HIAQAZ01"))
        for index, raw in enumerate(cases):
            with self.subTest(index=index):
                old, new = self.equivalent(raw, control.U64, 0)
                self.assertEqual(old.input_calls, new.input_calls)
                self.assertEqual(new.token_calls("word"), [])

    def test_invalid_scanner_result_finishes_74_before_journal_parser(self):
        raw = frame(literal(b"ABCDEFGH") + struct.pack("<BH", 2, 8) + b"\0" * 8, 64)
        for phase in (503, 507):
            for source in (self.before, self.after):
                item = ObservedWorkspace(source)
                item.load(raw)
                item.set_word(2056, 64)
                item.set_word(2032, 128)
                if phase == 507:
                    item.set_word(2272, 0)
                    item.set_word(2280, len(raw))
                    item.set_word(2256, 64)
                    fingerprint = item.functions["chunk_fingerprint"](item.state, control.ENCODED, len(raw))
                    item.functions["chunk_cache_store"](item.state, fingerprint, 0, len(raw))
                def forbidden(*args):
                    raise AssertionError("rejected token reached journal parser")
                item.functions["journal_bytes"] = forbidden
                with self.subTest(phase=phase, candidate=source is self.after):
                    self.assertEqual(item.scan(phase), 1)
                    self.assertEqual(struct.unpack_from("<2Q", item.output), (60, 74))
                    self.assertEqual(item.get_word(2032), 128)
                    self.assertEqual(item.decoded_writes, 0)

    def test_complete_encoded_extent_and_maximum_valid_output(self):
        raw = frame(literal(b"ABCDEFGH") + match(65488, 8) + literal(b"12345678"), 65504)
        self.assertLessEqual(len(raw), 65536)
        old, new = self.equivalent(raw, 65504, 65504)
        self.assertGreater(len(old.token_calls("word")), len(new.token_calls("word")))
        self.assertEqual(new.decoded_reads, 0)
        self.assertEqual(new.decoded_writes, 0)


if __name__ == "__main__":
    unittest.main()
