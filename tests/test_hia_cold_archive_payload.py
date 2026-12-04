"""Finite original/new archive data controls; no native or private execution."""
from __future__ import annotations
import ast
import os
from pathlib import Path
import struct
import unittest

from tools import hia_cold_archive_payload as author
from tools import hia_cold_archive_payload_readback as control

ROOT = Path(__file__).resolve().parents[1]


def frame(body, size=None, mode=0, magic=b"HIAQAZ02"):
    return struct.pack("<8s3Q", magic, len(body) if size is None else size, len(body), mode) + body


def rle_literal(raw):
    return struct.pack("<Q", len(raw) << 1) + raw


def rle_repeat(word, count):
    return struct.pack("<QQ", (count << 1) | 1, word)


def lz_literal(raw):
    return struct.pack("<BH", 0, len(raw)) + raw


def lz_match(amount, distance):
    return struct.pack("<BHH", 1, amount, distance)


def header(index, payload, *, failure=0):
    return struct.pack("<8s7Q", b"HIAQJL01", index, 1, 0, 0, payload, 0, failure)


class ColdArchivePayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.before, cls.after = control.bound_sources(ROOT)

    def pair(self):
        return control.Workspace(self.before), control.Workspace(self.after)

    def compare_decode(self, encoded, expected, remaining):
        old, new = self.pair()
        for item in (old, new):
            item.set_word(2056, remaining)
        first = old.decode(encoded, candidate=False)
        second = new.decode(encoded, candidate=True)
        self.assertEqual(first, len(expected))
        self.assertEqual(second, first)
        self.assertEqual(old.state[control.DECODED:control.DECODED + first], expected)
        self.assertEqual(old.observable_state(), new.observable_state())
        if remaining >= first:
            self.assertEqual(new.decoded_writes, 0)
            self.assertEqual(new.decoded_reads, 0)
            self.assertEqual(new.state[control.DECODED:control.DECODED_END],
                             b"\xa7" * (control.DECODED_END - control.DECODED))
        else:
            self.assertEqual(new.state[control.DECODED:control.DECODED + first], expected)
            self.assertEqual(old.decoded_writes, new.decoded_writes)
        return old, new

    def test_complete_source_relation_keeps_every_original_gate(self):
        report = control.source_relation(self.before, self.after)
        for name in ("advance", "admission", "deadline", "journal_bytes", "unpack_chunk",
                     "unpack_chunk_rle", "copy_forward", "chunk_fingerprint", "chunk_cache_store",
                     "journal_window_read", "transfer", "hashing", "inventory", "archiving", "sealing"):
            self.assertIn(name, report["unchanged_functions"])
        self.assertTrue(report["scanner_whole_ast_inverse"])
        self.assertEqual(report["added_private_functions"], 2)
        self.assertEqual(report["extra_product_fds"], 0)
        self.assertFalse(report["native_execution_or_qualification"])

    def test_projection_refuses_changed_header_parser_decoder_scanner_or_workspace(self):
        for before, after in (("get(w, 2056) != 0", "get(w, 2056) > 1"),
                              ("amount < 8", "amount < 7"),
                              ("mode > 1", "mode > 2"),
                              ("size = unpack_chunk(w, encoded)", "size = unpack_chunk(w, encoded - 1)"),
                              ("length(w) != 4194304", "length(w) != 8388608")):
            self.assertIn(before, self.before)
            with self.subTest(change=before), self.assertRaises(ValueError):
                author.specialize_archive_payload(self.before.replace(before, after, 1))
        with self.assertRaises(ValueError):
            author.specialize_archive_payload(self.after)

    def test_opaque_chunk_does_not_materialize_unobserved_bytes(self):
        # The same control can be run against the original source to preserve
        # a concrete before/after observation; this is not a product option.
        source = self.before if os.environ.get("HIA_ARCHIVE_PAYLOAD_CONTROL_USE_ORIGINAL") == "1" else self.after
        item = control.Workspace(source)
        item.set_word(2056, 65504)
        raw = frame(rle_repeat(0x4141414141414141, 8188), 65504, 1)
        self.assertEqual(item.decode(raw, candidate=True), 65504)
        self.assertEqual(item.decoded_writes, 0)
        self.assertEqual(item.parse(65504), 1)
        self.assertEqual(item.decoded_reads, 0)
        self.assertEqual(item.get_word(2056), 0)

    def test_exact_threshold_size_minus_one_equal_and_plus_one_for_all_modes(self):
        cases = [(frame(b"Z" * 64), b"Z" * 64),
                 (frame(rle_repeat(0x0807060504030201, 8), 64, 1), bytes(range(1, 9)) * 8),
                 (frame(lz_literal(b"ABCDEFGH") + lz_match(56, 8), 64, 2), b"ABCDEFGH" * 8)]
        for encoded, expected in cases:
            for remaining in (63, 64, 65):
                with self.subTest(mode=encoded[24], remaining=remaining):
                    old, new = self.compare_decode(encoded, expected, remaining)
                    if remaining >= 64:
                        self.assertEqual(old.parse(64), 1)
                        self.assertEqual(new.parse(64), 1)
                        self.assertEqual(old.observable_state(), new.observable_state())
                        self.assertEqual(new.get_word(2056), remaining - 64)
                        self.assertEqual(new.decoded_reads, 0)

    def test_raw_both_magics_and_maximum_decoded_extent(self):
        for magic in (b"HIAQAZ01", b"HIAQAZ02"):
            for size in (1, 7, 8, 63, 64, 65504):
                expected = (bytes(range(256)) * ((size + 255) // 256))[:size]
                with self.subTest(magic=magic, size=size):
                    self.compare_decode(frame(expected, magic=magic), expected, size)

    def test_rle_single_byte_nonuniform_word_and_mixed_literals(self):
        for value in (0, control.U64, 0x0807060504030201):
            body = rle_literal(b"pre") + rle_repeat(value, 7) + rle_literal(b"tail!")
            expected = b"pre" + struct.pack("<Q", value) * 7 + b"tail!"
            for magic in (b"HIAQAZ01", b"HIAQAZ02"):
                with self.subTest(value=value, magic=magic):
                    self.compare_decode(frame(body, len(expected), 1, magic), expected, len(expected))

    def test_lz_overlapping_distances_and_literal_tail(self):
        for distance in (1, 2, 7, 8, 17, 255):
            seed = bytes(range(distance))
            amount = 257
            repeated = (seed * ((amount + distance - 1) // distance))[:amount]
            expected = seed + repeated + b"TAIL"
            encoded = frame(lz_literal(seed) + lz_match(amount, distance) + lz_literal(b"TAIL"), len(expected), 2)
            with self.subTest(distance=distance):
                self.compare_decode(encoded, expected, len(expected))

    def test_every_chunk_header_check_runs_before_skip_eligibility(self):
        valid = frame(b"abcdefgh")
        bad = [valid[:n] for n in (0, 1, 8, 31, 32)]
        for at, value in ((0, 0), (8, 0), (8, 65505), (16, 9), (24, 3), (24, control.U64)):
            item = bytearray(valid)
            struct.pack_into("<Q", item, at, value)
            bad.append(bytes(item))
        bad.append(frame(lz_literal(b"abcdefgh"), 8, 2, b"HIAQAZ01"))
        for index, encoded in enumerate(bad):
            old, new = self.pair()
            old.set_word(2056, control.U64)
            new.set_word(2056, control.U64)
            with self.subTest(index=index):
                self.assertEqual(old.decode(encoded, candidate=False), 0)
                self.assertEqual(new.decode(encoded, candidate=True), 0)
                self.assertEqual(new.decoded_writes, 0)
        old, new = self.pair()
        for item, name in ((old, "unpack_chunk"), (new, "archive_unpack_chunk")):
            item.load(valid)
            item.set_word(2056, control.U64)
            self.assertEqual(item.functions[name](item.state, 65537), 0)

    def test_all_original_rle_token_rejections_remain(self):
        bodies = [b"\0", b"\0" * 7, struct.pack("<Q", 0), struct.pack("<Q", 1),
                  struct.pack("<Q", 16) + b"short", rle_repeat(7, 2),
                  rle_literal(b"1234567"), rle_literal(b"123456789"),
                  struct.pack("<QQ", control.U64, 7), rle_repeat(7, 1) + b"x"]
        for index, body in enumerate(bodies):
            old, new = self.pair()
            for item in (old, new):
                item.set_word(2056, 8)
            encoded = frame(body, 8, 1)
            with self.subTest(index=index):
                self.assertEqual(old.decode(encoded, candidate=False), 0)
                self.assertEqual(new.decode(encoded, candidate=True), 0)
                self.assertEqual(new.decoded_reads, 0)
                self.assertEqual(new.decoded_writes, 0)

    def test_all_original_lz_token_rejections_remain(self):
        bodies = [b"\0", b"\0\0", struct.pack("<BH", 0, 0),
                  struct.pack("<BH", 0, 9) + b"12345678", lz_literal(b"1234567"),
                  struct.pack("<BH", 2, 8), lz_match(8, 0), lz_match(8, 1),
                  lz_literal(b"1") + lz_match(7, 1),
                  lz_literal(b"1") + lz_match(8, 2),
                  lz_literal(b"1") + lz_match(8, 1),
                  lz_literal(b"1") + struct.pack("<BH", 1, 8) + b"\x01",
                  lz_literal(b"12345678") + b"x"]
        for index, body in enumerate(bodies):
            old, new = self.pair()
            for item in (old, new):
                item.set_word(2056, 8)
            encoded = frame(body, 8, 2)
            with self.subTest(index=index):
                self.assertEqual(old.decode(encoded, candidate=False), 0)
                self.assertEqual(new.decode(encoded, candidate=True), 0)
                self.assertEqual(new.decoded_reads, 0)
                self.assertEqual(new.decoded_writes, 0)

    def test_skip_across_chunks_then_split_record_header_falls_back(self):
        payload = bytes(range(157))
        first = header(0, len(payload))
        second = header(1, 8)
        chunks = [first[:17], first[17:] + payload[:9], payload[9:60],
                  payload[60:] + second[:21], second[21:] + b"end-data"]
        old, new = self.pair()
        skipped = []
        for index, raw in enumerate(chunks):
            encoded = frame(raw)
            remaining = old.get_word(2056)
            a, b = old.decode(encoded, candidate=False), new.decode(encoded, candidate=True)
            self.assertEqual((a, b), (len(raw), len(raw)))
            self.assertEqual(old.parse(a), 1)
            self.assertEqual(new.parse(b), 1)
            self.assertEqual(old.observable_state(), new.observable_state())
            if remaining >= len(raw):
                skipped.append(index)
                self.assertEqual(new.decoded_reads, 0)
                self.assertEqual(new.decoded_writes, 0)
            else:
                self.assertGreater(new.decoded_writes, 0)
        self.assertEqual(skipped, [2])
        self.assertEqual((new.get_word(2040), new.get_word(2048), new.get_word(2056)), (2, 0, 0))

    def test_exact_payload_end_then_first_header_cannot_read_stale_output(self):
        old, new = self.pair()
        for raw in (header(0, 16), b"opaque-payload!!", header(1, 0)):
            encoded = frame(raw)
            a, b = old.decode(encoded, candidate=False), new.decode(encoded, candidate=True)
            self.assertEqual(old.parse(a), new.parse(b))
            self.assertEqual(old.observable_state(), new.observable_state())
        self.assertEqual(new.get_word(2040), 2)
        self.assertEqual(new.get_word(2056), 0)
        self.assertGreater(new.decoded_reads, 0)
        self.assertEqual(new.state[12000:12064], header(1, 0))

    def test_bad_record_header_after_opaque_chunk_still_rejects(self):
        old, new = self.pair()
        for item in (old, new):
            item.set_word(2056, 8)
        encoded = frame(b"abcdefgh")
        a, b = old.decode(encoded, candidate=False), new.decode(encoded, candidate=True)
        self.assertEqual((old.parse(a), new.parse(b)), (1, 1))
        encoded = frame(header(0, 0, failure=74))
        a, b = old.decode(encoded, candidate=False), new.decode(encoded, candidate=True)
        self.assertEqual((old.parse(a), new.parse(b)), (0, 0))
        self.assertGreater(new.decoded_writes, 0)

    def prepare_scan(self, item, encoded, *, reference=False, expected=None):
        item.load(encoded)
        item.set_word(2056, 64)
        item.set_word(2032, 128)
        if reference:
            item.set_word(2272, 0)
            item.set_word(2280, len(encoded))
            item.set_word(2256, 64 if expected is None else expected)
            fingerprint = item.functions["chunk_fingerprint"](item.state, control.ENCODED, len(encoded))
            item.functions["chunk_cache_store"](item.state, fingerprint, 0, len(encoded))

    def test_failure_terminates_both_scan_paths_before_parser_or_offset_advance(self):
        # Original decoding writes eight bytes before the malformed token.
        # Those failure-side writes intentionally differ; neither may be used.
        encoded = frame(lz_literal(b"ABCDEFGH") + struct.pack("<BH", 2, 8), 64, 2)
        for phase in (503, 507):
            old, new = self.pair()
            for item in (old, new):
                self.prepare_scan(item, encoded, reference=phase == 507)
                def forbidden(*args):
                    raise AssertionError("failed chunk reached journal_bytes")
                item.functions["journal_bytes"] = forbidden
                self.assertEqual(item.scan(phase), 1)
                self.assertEqual(struct.unpack_from("<2Q", item.output), (60, 74))
                self.assertEqual(item.get_word(2032), 128)
                self.assertEqual(item.get_word(2056), 64)
            self.assertGreater(old.decoded_writes, 0)
            self.assertEqual(new.decoded_writes, 0)
            self.assertEqual(old.observable_state(), new.observable_state())

    def test_valid_reference_keeps_fingerprint_extent_and_original_parser(self):
        encoded = frame(bytes(range(64)))
        old, new = self.pair()
        for item in (old, new):
            self.prepare_scan(item, encoded, reference=True)
            self.assertEqual(item.scan(507), 4)
            self.assertEqual(item.get_word(2032), 168)
            self.assertEqual(item.get_word(2056), 0)
        self.assertEqual(old.observable_state(), new.observable_state())
        self.assertGreater(old.decoded_writes, 0)
        self.assertEqual(new.decoded_writes, 0)
        self.assertEqual(new.decoded_reads, 0)

    def test_reference_fingerprint_and_promised_size_fail_before_parser(self):
        encoded = frame(bytes(range(64)))
        for wrong in ("fingerprint", "offset", "extent", "size"):
            for source in (self.before, self.after):
                item = control.Workspace(source)
                self.prepare_scan(item, encoded, reference=True, expected=63 if wrong == "size" else 64)
                fingerprint = item.functions["chunk_fingerprint"](item.state, control.ENCODED, len(encoded))
                slot = item.functions["chunk_cache_slot"](fingerprint)
                if wrong != "size":
                    at = slot + {"fingerprint": 0, "offset": 8, "extent": 16}[wrong]
                    item.set_word(at, item.get_word(at) ^ 1)
                item.functions["journal_bytes"] = lambda *args: self.fail("invalid reference reached parser")
                with self.subTest(wrong=wrong, candidate=source is self.after):
                    self.assertEqual(item.scan(507), 1)
                    self.assertEqual(struct.unpack_from("<2Q", item.output), (60, 74))

    def test_full_scan_still_issues_original_deadline_and_final_count_checks(self):
        old, new = self.pair()
        for item in (old, new):
            item.set_word(10024, 100)
            self.assertEqual(item.scan(500), 1)
            self.assertEqual(struct.unpack_from("<3Q", item.output), (228, 1, 1400))
            item.set_word(2032, 100)
            item.set_word(2056, 1)
            self.assertEqual(item.scan(500), 1)
            self.assertEqual(struct.unpack_from("<2Q", item.output), (60, 74))
        self.assertEqual(old.observable_state(), new.observable_state())


if __name__ == "__main__":
    unittest.main()
