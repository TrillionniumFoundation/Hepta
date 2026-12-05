"""Finite source controls for one sealed-journal reverse fingerprint index.

The policies run as ordinary Python data functions. A p24 fixture models the
already-admitted lifecycle; it does not create a sealed fd or parent capability.
Raw I/O requests are compared, never dispatched. Every real product budget is
unchanged. New private table fields are excluded from whole-state equality.
"""
import ast
import copy
import gc
import os
from pathlib import Path
import struct
import unittest

from tools import hia_cold_archive_payload_readback as base
from tools.hia_cold_archive_validated_backref import specialize_archive_validated_backref
from tools import hia_cold_archive_reverse_fingerprint as author

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = "tests/fixtures/hia_cold_archive_reverse_fingerprint_original.py.txt"
CURRENT = "tools/generate_hia_cold_master_archive.py"
SOURCE_INPUTS = None
U64 = (1 << 64) - 1
CACHE = 3342336
END = 3866624


def source_pair():
    paths = set(base.DEPENDENCIES) | {ORIGINAL, CURRENT}
    inputs = SOURCE_INPUTS
    if inputs is None:
        inputs = {path: base.source_bytes(ROOT / path) for path in paths}
    for path, pin in base.DEPENDENCIES.items():
        base.require(base.pin(inputs[path])["git_blob"] == pin, "complete dependency " + path)
    old_author = inputs[ORIGINAL]
    base.require(base.pin(old_author)["git_blob"] == author.PARENT_AUTHOR_GIT,
                 "complete original F4 author")
    base.require(author.validated_component_author(inputs[CURRENT]) == old_author,
                 "actual new author complete two-hunk inverse")
    f3 = base.component_author(old_author)
    before = specialize_archive_validated_backref(base.policy_source(f3, inputs))
    after = author.specialize_archive_reverse_fingerprint(before)
    if os.environ.get("HIA_ARCHIVE_FINGERPRINT_CONTROL_USE_ORIGINAL") == "1":
        after = before
    return before, after


def q(*v):
    return struct.pack("<" + "Q" * len(v), *v)


def chunk(payload, size, mode=0, magic=b"HIAQAZ01"):
    return magic + q(size, len(payload), mode) + payload


def examples():
    return {
        "raw": chunk(bytes(range(128)), 128),
        "rle": chunk(q(16 << 1) + b"abcdefghijklmnop" + q(29) + b"QwErTyUi", 128, 1),
        "lz": chunk(b"\0" + struct.pack("<H", 32) + bytes(range(32)) +
                    b"\1" + struct.pack("<HH", 96, 32), 128, 2, b"HIAQAZ02"),
    }


def journal_header(payload=16):
    return b"HIAQJL01" + q(0, 1, 0, 0, 0, payload, 0)


def reverse(offset):
    return CACHE + ((offset ^ (offset >> 13)) & 8191) * 64 + 32


class Observed(base.Workspace):
    def __init__(self, source):
        gc.collect()
        super().__init__(source)
        self.fingerprint_calls = 0
        self.fingerprint_bytes = 0
        self.decoder_calls = 0
        self.parser_calls = 0
        fp = self.functions["chunk_fingerprint"]
        decode = self.functions["archive_unpack_chunk"]
        parse = self.functions["journal_bytes"]
        def fingerprint(w, start, size):
            self.fingerprint_calls += 1
            self.fingerprint_bytes += size
            return fp(w, start, size)
        def decoder(w, size):
            self.decoder_calls += 1
            return decode(w, size)
        def parser(w, size):
            self.parser_calls += 1
            return parse(w, size)
        self.functions["chunk_fingerprint"] = fingerprint
        self.functions["archive_unpack_chunk"] = decoder
        self.functions["journal_bytes"] = parser

    def admit(self, fd=37, extent=1048576):
        self.set_word(2008, fd)
        self.set_word(10024, extent)
        self.state[4096:4128] = bytes(32)
        self.state[10032:10064] = bytes(32)
        return self.functions["admission"](self.request, self.output, self.state, 24, 0)

    def initial(self, raw, offset=0, skip=1048576):
        self.load(raw)
        self.set_word(2032, offset)
        self.set_word(2056, skip)
        return self.scan(503)

    def reference(self, raw, skip=128, prior=0, current=None):
        self.load(raw)
        self.set_word(2032, len(raw) if current is None else current)
        self.set_word(2056, skip)
        self.set_word(2256, struct.unpack_from("<Q", raw, 8)[0])
        self.set_word(2272, prior)
        self.set_word(2280, len(raw))
        return self.scan(507)

    def observed(self):
        # Only the new lifecycle word and new private cache fields may differ.
        forward = b"".join(self.state[i:i + 24] for i in range(CACHE, END, 64))
        return (bytes(self.state[:2368]), bytes(self.state[2376:CACHE]), forward,
                bytes(self.state[END:]), bytes(self.output))

    def exit_code(self):
        base.require(self.word(self.output, 0) == 60, "actual original exit request")
        return self.word(self.output, 8)


class ArchiveReverseFingerprintControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.after = source_pair()

    def pair(self, admitted=True):
        a, b = Observed(self.before), Observed(self.after)
        if admitted:
            a.admit()
            b.admit()
        return a, b

    def equal(self, a, b, ra, rb):
        self.assertEqual(ra, rb)
        self.assertEqual(a.observed(), b.observed())

    def prime(self, a, b, raw, offset=0):
        self.equal(a, b, a.initial(raw, offset), b.initial(raw, offset))

    def test_repeated_checked_physical_extent_avoids_repeat_fingerprint(self):
        raw = examples()["lz"]
        a, b = self.pair()
        self.prime(a, b, raw)
        self.equal(a, b, a.reference(raw), b.reference(raw))
        self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (2, 1))
        self.assertEqual((a.fingerprint_bytes, b.fingerprint_bytes), (len(raw) * 2, len(raw)))
        self.assertEqual((a.decoder_calls, b.decoder_calls), (1, 1))
        self.assertEqual((a.parser_calls, b.parser_calls), (2, 2))

    def test_raw_rle_lz_and_both_opaque_threshold_sides(self):
        for name, raw in examples().items():
            for skip in (127, 128, 129):
                with self.subTest(name=name, skip=skip):
                    a, b = self.pair()
                    self.prime(a, b, raw)
                    self.equal(a, b, a.reference(raw, skip), b.reference(raw, skip))
                    self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (2, 1))
                    self.assertEqual(a.decoder_calls, b.decoder_calls)

    def test_actual_header_and_split_header_are_still_materialized(self):
        for first, skip in (
            (chunk(journal_header(64) + b"x" * 64, 128), 0),
            (chunk(b"x" * 127 + journal_header()[:1], 128), 127),
        ):
            a, b = self.pair()
            self.prime(a, b, first)
            self.equal(a, b, a.reference(first, skip), b.reference(first, skip))
            self.assertEqual((a.decoder_calls, b.decoder_calls), (2, 2))
            if skip:
                tail = chunk(journal_header()[1:] + b"y" * 16, 79)
                self.equal(a, b, a.initial(tail, skip=0), b.initial(tail, skip=0))

    def test_without_p24_lifecycle_full_fingerprint_still_runs(self):
        raw = examples()["raw"]
        a, b = self.pair(admitted=False)
        for w in (a, b):
            w.set_word(2008, 37)
            w.set_word(10024, 1048576)
        self.prime(a, b, raw)
        self.equal(a, b, a.reference(raw), b.reference(raw))
        self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (2, 2))

    def test_changed_fd_or_lifecycle_marker_forces_original_full_path(self):
        raw = examples()["raw"]
        for at in (2008, 2368):
            with self.subTest(at=at):
                a, b = self.pair()
                self.prime(a, b, raw)
                if at == 2008:
                    a.set_word(at, 39)
                b.set_word(at, 39)
                self.equal(a, b, a.reference(raw), b.reference(raw))
                self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (2, 2))

    def test_new_p24_clears_both_indexes_even_with_same_fd_number(self):
        raw = examples()["rle"]
        a, b = self.pair()
        self.prime(a, b, raw)
        self.assertNotEqual(b.state[CACHE:END], bytes(END - CACHE))
        a.admit()
        b.admit()
        self.assertEqual(b.state[CACHE:END], bytes(END - CACHE))
        self.assertEqual(b.get_word(2368), 37)
        self.equal(a, b, a.reference(raw), b.reference(raw))
        self.assertEqual(b.exit_code(), 74)
        self.assertEqual((a.decoder_calls, b.decoder_calls), (1, 1))

    def test_reverse_entry_each_mismatch_falls_back_without_new_rejection(self):
        raw = examples()["rle"]
        for field in (0, 8, 16, 24):
            with self.subTest(field=field):
                a, b = self.pair()
                self.prime(a, b, raw)
                b.set_word(reverse(0) + field, b.get_word(reverse(0) + field) ^ 1)
                self.equal(a, b, a.reference(raw), b.reference(raw))
                self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (2, 2))

    def test_forward_entry_each_original_mismatch_retains_original_refusal(self):
        raw = examples()["rle"]
        for field in (0, 8, 16):
            with self.subTest(field=field):
                a, b = self.pair()
                self.prime(a, b, raw)
                for w in (a, b):
                    fp = w.functions["chunk_fingerprint"](w.state, 800000, len(raw))
                    slot = w.functions["chunk_cache_slot"](fp)
                    w.set_word(slot + field, w.get_word(slot + field) ^ 1)
                self.equal(a, b, a.reference(raw), b.reference(raw))
                self.assertEqual(b.exit_code(), 74)
                self.assertEqual((a.decoder_calls, b.decoder_calls), (1, 1))

    def test_forward_fd_mismatch_falls_back_to_complete_original_check(self):
        raw = examples()["raw"]
        a, b = self.pair()
        self.prime(a, b, raw)
        slot = b.functions["chunk_cache_slot"](b.get_word(reverse(0) + 8))
        b.set_word(slot + 24, 123)
        self.equal(a, b, a.reference(raw), b.reference(raw))
        self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (2, 2))

    def test_forward_collision_preserves_original_offset_refusal(self):
        one = chunk(bytes(128), 128)
        two = chunk(q(8192) + bytes(120), 128)
        a, b = self.pair()
        self.prime(a, b, one)
        first = b.get_word(reverse(0) + 8)
        self.prime(a, b, two, offset=len(one))
        second = b.get_word(reverse(len(one)) + 8)
        self.assertNotEqual(first, second)
        self.assertEqual(b.functions["chunk_cache_slot"](first),
                         b.functions["chunk_cache_slot"](second))
        self.equal(a, b, a.reference(one, current=len(one) + len(two)),
                   b.reference(one, current=len(one) + len(two)))
        self.assertEqual(b.exit_code(), 74)

    def test_reverse_collision_keeps_original_forward_hit_by_fallback(self):
        one = examples()["raw"]
        two = chunk(b"x" * 128, 128)
        collision = 8193  # 8193 XOR (8193 >> 13) has low 13 bits zero.
        self.assertEqual(reverse(0), reverse(collision))
        a, b = self.pair()
        self.prime(a, b, one)
        first = b.get_word(reverse(0) + 8)
        self.prime(a, b, two, offset=collision)
        second = b.get_word(reverse(collision) + 8)
        self.assertNotEqual(b.functions["chunk_cache_slot"](first),
                            b.functions["chunk_cache_slot"](second))
        self.equal(a, b, a.reference(one, current=collision + len(two)),
                   b.reference(one, current=collision + len(two)))
        self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (3, 3))

    def test_zero_fingerprint_is_not_confused_with_missing_slot(self):
        b = Observed(self.after)
        b.admit()
        b.functions["chunk_cache_store"](b.state, 0, 0, 64)
        self.assertEqual(b.functions["archive_validated_fingerprint_slot"](b.state, 0, 64), CACHE)

    def test_extent_and_stale_physical_offset_cannot_hit_reverse_index(self):
        raw = examples()["raw"]
        a, b = self.pair()
        self.prime(a, b, raw)
        lookup = b.functions["archive_validated_fingerprint_slot"]
        for offset, amount in ((1, len(raw)), (0, len(raw) - 1), (0, 63),
                               (0, 65537), (1048576, 64), (1048577, 64)):
            with self.subTest(offset=offset, amount=amount):
                self.assertEqual(lookup(b.state, offset, amount), 0)

    def test_invalid_first_chunk_never_creates_forward_or_reverse_authority(self):
        good = examples()["lz"]
        bad = [
            b"invalid!" + good[8:],
            good[:8] + q(0) + good[16:],
            good[:16] + q(len(good) - 31) + good[24:],
            good[:24] + q(3) + good[32:],
            good[:-2] + b"\0\0",
            good[:-2] + struct.pack("<H", 33),
            chunk(q(0) + bytes(32), 128, 1),
            chunk(b"\0\0\0" + bytes(40), 128, 2, b"HIAQAZ02"),
        ]
        for raw in bad:
            a, b = self.pair()
            self.equal(a, b, a.initial(raw), b.initial(raw))
            self.assertEqual(b.exit_code(), 74)
            self.assertEqual(b.state[CACHE:END], bytes(END - CACHE))
            self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (0, 0))

    def test_two_direct_preads_still_observe_same_fd_offsets_and_extents(self):
        raw = examples()["lz"]
        a, b = self.pair()
        self.prime(a, b, raw)
        for w in (a, b):
            w.set_word(2032, len(raw))
            w.set_word(2256, 128)
            w.set_word(800032, 0)
        self.equal(a, b, a.scan(505), b.scan(505))
        self.assertEqual(tuple(b.word(b.output, i * 8) for i in range(5)),
                         (17, 37, 800000, 32, 0))
        for w in (a, b):
            w.load(raw)
        self.equal(a, b, a.scan(506), b.scan(506))
        self.assertEqual(tuple(b.word(b.output, i * 8) for i in range(5)),
                         (17, 37, 800032, len(raw) - 32, 32))

    def test_partial_eintr_eof_error_and_oversize_pread_paths_stay_equal(self):
        raw = examples()["raw"]
        for returns in ((U64 - 3, 1, 31), (0,), (U64 - 4,), (33,)):
            with self.subTest(returns=returns):
                a, b = self.pair()
                self.prime(a, b, raw)
                for w in (a, b):
                    w.set_word(2032, len(raw))
                    w.set_word(2256, 128)
                    w.set_word(800032, 0)
                    w.scan(505)
                for returned in returns:
                    ra = a.functions["transfer"](a.request, a.output, a.state, 201, returned)
                    rb = b.functions["transfer"](b.request, b.output, b.state, 201, returned)
                    self.equal(a, b, ra, rb)
                self.assertEqual((a.fingerprint_calls, b.fingerprint_calls), (1, 1))
                if returns != (U64 - 3, 1, 31):
                    self.assertEqual(b.exit_code(), 74)

    def test_complete_parent_pin_refuses_seal_read_hash_deadline_or_parser_changes(self):
        changes = [
            ("r & 15 != 15", "r & 7 != 7"),
            ("fill_range(w, 3342336, 524288, 0)", "fill_range(w, 3342336, 524224, 0)"),
            ("get(w, 1400) * 1000000000 + get(w, 1408) >= uint(s, 16, 8)",
             "get(w, 1400) * 1000000000 + get(w, 1408) > uint(s, 16, 8)"),
            ("return reading(o, w, get(w, 2008), 800000, 32, prior, 506)",
             "return reading(o, w, get(w, 2008), 800000, 31, prior, 506)"),
            ("fingerprint = chunk_fingerprint(w, 800000, get(w, 2280))",
             "fingerprint = chunk_fingerprint(w, 800000, get(w, 2280) - 1)"),
            ("get(w, 12056) != 0", "get(w, 12056) != 1"),
            ("amount < 8", "amount < 7"),
        ]
        for old, new in changes:
            self.assertIn(old, self.before)
            with self.subTest(old=old), self.assertRaises(ValueError):
                author.specialize_archive_reverse_fingerprint(self.before.replace(old, new, 1))
        with self.assertRaises(ValueError):
            author.specialize_archive_reverse_fingerprint(self.after)

    def test_complete_inverse_and_only_three_old_functions_change(self):
        before, after = ast.parse(self.before), ast.parse(self.after)
        old = {n.name: n for n in before.body}
        new = {n.name: n for n in after.body}
        self.assertEqual(set(new) - set(old), {"archive_validated_fingerprint_slot"})
        for name in old:
            if name not in {"admission", "journal_scan", "chunk_cache_store"}:
                self.assertEqual(ast.dump(old[name]), ast.dump(new[name]), name)
        cleared = author._branch(new["admission"], "p == 24")
        marker = ast.parse("put(w, 2368, get(w, 2008))").body[0]
        markers = [i for i, n in enumerate(cleared.body) if author._same(n, marker)]
        self.assertEqual(len(markers), 1)
        del cleared.body[markers[0]]
        scan = author._branch(new["journal_scan"], "p == 507")
        expected = ast.parse(author.NEW_LOOKUP).body
        self.assertTrue(all(author._same(a, b) for a, b in zip(scan.body[:len(expected)], expected)))
        scan.body[:len(expected)] = ast.parse(author.OLD_LOOKUP).body
        i = after.body.index(new["chunk_cache_store"])
        after.body[i] = ast.parse(author.OLD_STORE).body[0]
        after.body.remove(new["archive_validated_fingerprint_slot"])
        self.assertEqual(ast.dump(before), ast.dump(after))

    def test_full_author_projection_rejects_extra_changes(self):
        raw = SOURCE_INPUTS[CURRENT] if SOURCE_INPUTS is not None else base.source_bytes(ROOT / CURRENT)
        restored = author.validated_component_author(raw)
        self.assertEqual(base.pin(restored)["git_blob"], author.PARENT_AUTHOR_GIT)
        with self.assertRaises(ValueError):
            author.validated_component_author(raw + b"\n")


if __name__ == "__main__":
    unittest.main()
