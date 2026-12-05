"""Finite source-driven controls for the sealed archive AZ03 optimization.

These controls execute pinned HIA policy text as ordinary Python data functions.
They do not execute native code, create a ParentAdmission, or claim that a whole
archive has been admitted. The sealed-file precondition is checked structurally;
the memory adapter supplies bytes and exposes every original read request.
"""
import ast
import copy
import gc
from pathlib import Path
import struct
import unittest

from tools import hia_cold_archive_payload_readback as base
from tools.hia_cold_archive_validated_backref import specialize_archive_validated_backref
from tools.hia_cold_archive_reverse_fingerprint import validated_component_author

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "tests/fixtures/hia_cold_archive_validated_backref_original.py.txt"
FIXTURE_GIT = "b68a8f9fca2a69b9e6ed68b082785dde0a71d298"
AUTHOR = "tools/generate_hia_cold_master_archive.py"
ADDED_IMPORT = "from tools.hia_cold_archive_validated_backref import specialize_archive_validated_backref\n"
OLD_RETURN = " return specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True))))"
NEW_RETURN = " return specialize_archive_validated_backref(specialize_archive_lz_word(specialize_archive_payload(specialize(accelerate(text,bulk=True,word=True)))))"
SOURCE_INPUTS = None
POLICY_OVERRIDE = None
U64 = (1 << 64) - 1


def source_pair():
    inputs = SOURCE_INPUTS
    if inputs is None:
        paths = set(base.DEPENDENCIES) | {FIXTURE, AUTHOR}
        inputs = {path: base.source_bytes(ROOT / path) for path in paths}
    for path, expected in base.DEPENDENCIES.items():
        base.require(base.pin(inputs[path])["git_blob"] == expected, "original dependency: " + path)
    original = inputs[FIXTURE]
    base.require(base.pin(original)["git_blob"] == FIXTURE_GIT, "complete F3 archive fixture")
    old_author = original.decode()
    new_author = validated_component_author(inputs[AUTHOR]).decode()
    base.require(new_author.count(ADDED_IMPORT) == 1 and new_author.count(NEW_RETURN) == 1,
                 "exact one import and one author composition")
    inverse = new_author.replace(ADDED_IMPORT, "", 1).replace(NEW_RETURN, OLD_RETURN, 1)
    base.require(inverse == old_author, "normal author complete byte inverse")
    before = base.policy_source(original, inputs)
    after = specialize_archive_validated_backref(before)
    if POLICY_OVERRIDE == "original":
        after = before
    return before, after


def q(*values):
    return struct.pack("<" + "Q" * len(values), *values)


def chunk(payload, decoded, mode, magic=b"HIAQAZ01"):
    return magic + q(decoded, len(payload), mode) + payload


def examples():
    raw = chunk(bytes(range(128)), 128, 0)
    rle = chunk(q(16 << 1) + b"abcdefghijklmnop" +
                q((14 << 1) | 1) + b"QwErTyUi", 128, 1)
    lz = chunk(b"\x00" + struct.pack("<H", 32) + bytes(range(32)) +
               b"\x01" + struct.pack("<HH", 96, 32), 128, 2, b"HIAQAZ02")
    return {"raw": raw, "rle": rle, "lz": lz}


def header(payload=16):
    return b"HIAQJL01" + q(0, 1, 0, 0, 0, payload, 0)


class Observed(base.Workspace):
    def __init__(self, source):
        gc.collect()
        super().__init__(source)
        self.decoder_calls = 0
        self.parser_calls = 0
        original_decoder = self.functions["archive_unpack_chunk"]
        original_parser = self.functions["journal_bytes"]
        def decode(w, n):
            self.decoder_calls += 1
            return original_decoder(w, n)
        def parse(w, n):
            self.parser_calls += 1
            return original_parser(w, n)
        self.functions["archive_unpack_chunk"] = decode
        self.functions["journal_bytes"] = parse

    def initial(self, raw, skip=1048576, offset=0):
        self.load(raw)
        self.set_word(2032, offset)
        self.set_word(2056, skip)
        result = self.scan(503)
        return result

    def reference(self, raw, skip, prior=0, current=None):
        self.load(raw)
        self.set_word(2032, len(raw) if current is None else current)
        self.set_word(2056, skip)
        self.set_word(2256, struct.unpack_from("<Q", raw, 8)[0])
        self.set_word(2272, prior)
        self.set_word(2280, len(raw))
        return self.scan(507)

    def snapshot(self):
        return bytes(self.state), bytes(self.output)

    def exit_code(self):
        base.require(self.word(self.output, 0) == 60, "original exit syscall")
        return self.word(self.output, 8)


class ArchiveValidatedBackrefControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.after = source_pair()

    def pair(self):
        return Observed(self.before), Observed(self.after)

    def equal(self, a, b, ra, rb):
        self.assertEqual(ra, rb)
        self.assertEqual(a.snapshot(), b.snapshot())

    def test_complete_policy_inverse_and_all_other_functions(self):
        old = ast.parse(self.before)
        new = ast.parse(self.after)
        a = {n.name: n for n in old.body}
        b = {n.name: n for n in new.body}
        self.assertEqual(list(a), list(b))
        for name in a:
            if name != "journal_scan":
                self.assertEqual(ast.dump(a[name]), ast.dump(b[name]), name)
        scan = copy.deepcopy(b["journal_scan"])
        branch = next(n for n in scan.body if isinstance(n, ast.If)
                      and ast.unparse(n.test) == "p == 507")
        target = next(i for i, n in enumerate(branch.body)
                      if isinstance(n, ast.If) and ast.unparse(n.test) == "get(w, 2056) >= get(w, 2256)")
        branch.body[target:target + 1] = ast.parse("size = archive_unpack_chunk(w, get(w, 2280))").body
        self.assertEqual(ast.dump(scan), ast.dump(a["journal_scan"]))

    def test_second_application_is_rejected(self):
        with self.assertRaises(ValueError):
            specialize_archive_validated_backref(self.after)

    def test_seal_or_table_reset_change_is_rejected(self):
        for before, after in [
            ("r & 15 != 15", "r & 7 != 7"),
            ("fill_range(w, 3342336, 524288, 0)", "fill_range(w, 3342336, 524224, 0)"),
            ("now >= uint(s, 16, 8)", "now > uint(s, 16, 8)"),
        ]:
            # The deadline spelling belongs to the master; use the archive's
            # exact clock expression if this whole-function mutation is absent.
            if before not in self.before:
                before = "get(w, 1400) * 1000000000 + get(w, 1408) >= uint(s, 16, 8)"
                after = before.replace(">=", ">")
            self.assertIn(before, self.before)
            with self.subTest(before=before), self.assertRaises(ValueError):
                specialize_archive_validated_backref(self.before.replace(before, after, 1))

    def test_cache_insertion_or_lookup_change_is_rejected(self):
        for before, after in [
            ("put(w, slot + 8, offset + 1)", "put(w, slot + 8, offset)"),
            ("get(w, slot + 16) != get(w, 2280)", "get(w, slot + 16) == get(w, 2280)"),
        ]:
            self.assertIn(before, self.before)
            with self.subTest(before=before), self.assertRaises(ValueError):
                specialize_archive_validated_backref(self.before.replace(before, after, 1))

    def test_original_admission_clears_every_cache_byte(self):
        a, b = self.pair()
        for w in (a, b):
            w.state[3342336:3866624] = b"\xff" * 524288
            w.state[4096:4128] = bytes(32)
            w.state[10032:10064] = bytes(32)
        ra = a.functions["admission"](a.request, a.output, a.state, 24, 0)
        rb = b.functions["admission"](b.request, b.output, b.state, 24, 0)
        self.equal(a, b, ra, rb)
        self.assertEqual(b.state[3342336:3866624], bytes(524288))

    def test_first_physical_chunk_always_decodes(self):
        for name, raw in examples().items():
            with self.subTest(name=name):
                a, b = self.pair()
                self.equal(a, b, a.initial(raw), b.initial(raw))
                self.assertEqual((a.decoder_calls, b.decoder_calls), (1, 1))
                fingerprint = b.functions["chunk_fingerprint"](b.state, 800000, len(raw))
                slot = b.functions["chunk_cache_slot"](fingerprint)
                self.assertEqual(b.get_word(slot + 8), 1)
                self.assertEqual(b.get_word(slot + 16), len(raw))

    def test_equal_and_greater_payload_threshold_reuse_checked_size(self):
        for name, raw in examples().items():
            for skip in (128, 129, 65504):
                with self.subTest(name=name, skip=skip):
                    a, b = self.pair()
                    self.equal(a, b, a.initial(raw), b.initial(raw))
                    self.equal(a, b, a.reference(raw, skip), b.reference(raw, skip))
                    self.assertEqual((a.decoder_calls, b.decoder_calls), (2, 1))
                    self.assertEqual(b.get_word(2056), skip - 128)
                    self.assertEqual((a.parser_calls, b.parser_calls), (2, 2))

    def test_size_minus_one_still_materializes_header_byte(self):
        for name, raw in examples().items():
            with self.subTest(name=name):
                a, b = self.pair()
                self.equal(a, b, a.initial(raw), b.initial(raw))
                self.equal(a, b, a.reference(raw, 127), b.reference(raw, 127))
                self.assertEqual((a.decoder_calls, b.decoder_calls), (2, 2))
                self.assertEqual(b.get_word(2048), 1)
                self.assertGreater(b.decoded_reads, 0)

    def test_whole_record_header_reference_still_decodes(self):
        raw = chunk(header(64) + b"x" * 64, 128, 0)
        a, b = self.pair()
        self.equal(a, b, a.initial(raw), b.initial(raw))
        self.equal(a, b, a.reference(raw, 0), b.reference(raw, 0))
        self.assertEqual((a.decoder_calls, b.decoder_calls), (2, 2))
        self.assertEqual((b.get_word(2040), b.get_word(2048), b.get_word(2056)), (1, 0, 0))

    def test_payload_to_split_header_then_next_chunk(self):
        first = chunk(b"x" * 127 + header()[:1], 128, 0)
        following = chunk(header()[1:] + b"y" * 16, 79, 0)
        a, b = self.pair()
        self.equal(a, b, a.initial(first), b.initial(first))
        self.equal(a, b, a.reference(first, 127), b.reference(first, 127))
        for w in (a, b):
            w.load(following)
        self.equal(a, b, a.scan(503), b.scan(503))
        self.assertEqual((b.get_word(2040), b.get_word(2048), b.get_word(2056)), (1, 0, 0))

    def test_empty_cache_cannot_authorize_a_reference(self):
        raw = examples()["lz"]
        a, b = self.pair()
        self.equal(a, b, a.reference(raw, 128), b.reference(raw, 128))
        self.assertEqual(b.exit_code(), 74)
        self.assertEqual((a.decoder_calls, b.decoder_calls, b.parser_calls), (0, 0, 0))

    def test_wrong_cache_offset_extent_or_fingerprint_rejects(self):
        for delta in (0, 8, 16):
            with self.subTest(cache_field=delta):
                raw = examples()["rle"]
                a, b = self.pair()
                self.equal(a, b, a.initial(raw), b.initial(raw))
                for w in (a, b):
                    fingerprint = w.functions["chunk_fingerprint"](w.state, 800000, len(raw))
                    slot = w.functions["chunk_cache_slot"](fingerprint)
                    w.set_word(slot + delta, w.get_word(slot + delta) ^ 1)
                self.equal(a, b, a.reference(raw, 128), b.reference(raw, 128))
                self.assertEqual(b.exit_code(), 74)
                self.assertEqual((a.decoder_calls, b.decoder_calls), (1, 1))

    def test_real_cache_slot_collision_preserves_offset_rejection(self):
        first = chunk(bytes(128), 128, 0)
        second = chunk(q(8192) + bytes(120), 128, 0)
        a, b = self.pair()
        for w in (a, b):
            self.assertEqual(w.initial(first), 4)
            fp1 = w.functions["chunk_fingerprint"](w.state, 800000, len(first))
            self.assertEqual(w.initial(second, offset=len(first)), 4)
            fp2 = w.functions["chunk_fingerprint"](w.state, 800000, len(second))
            self.assertNotEqual(fp1, fp2)
            self.assertEqual(w.functions["chunk_cache_slot"](fp1), w.functions["chunk_cache_slot"](fp2))
        self.equal(a, b, a.reference(first, 128, current=len(first) + len(second)),
                   b.reference(first, 128, current=len(first) + len(second)))
        self.assertEqual(b.exit_code(), 74)
        self.assertEqual((a.decoder_calls, b.decoder_calls), (2, 2))

    def test_invalid_first_chunk_cannot_insert_validation(self):
        good = examples()["lz"]
        bad = {
            "magic": b"invalid!" + good[8:],
            "mode": good[:24] + q(3) + good[32:],
            "decoded_zero": good[:8] + q(0) + good[16:],
            "decoded_too_large": good[:8] + q(65505) + good[16:],
            "extent": good[:16] + q(len(good) - 31) + good[24:],
            "literal_zero": chunk(b"\0\0\0" + bytes(40), 128, 2, b"HIAQAZ02"),
            "rle_zero": chunk(q(0) + bytes(32), 128, 1),
            "distance_zero": good[:-2] + b"\0\0",
            "distance_exceeds_output": good[:-2] + struct.pack("<H", 33),
            "output_overflow": good[:-4] + struct.pack("<HH", 97, 32),
            "unknown_token": good[:67] + b"\x02" + good[68:],
        }
        for name, raw in bad.items():
            with self.subTest(name=name):
                a, b = self.pair()
                self.equal(a, b, a.initial(raw), b.initial(raw))
                self.assertEqual(b.exit_code(), 74)
                self.assertEqual(b.state[3342336:3866624], bytes(524288))
                self.assertEqual((a.parser_calls, b.parser_calls), (0, 0))

    def test_original_direct_preads_and_fingerprint_are_kept(self):
        raw = examples()["lz"]
        a, b = self.pair()
        self.equal(a, b, a.initial(raw), b.initial(raw))
        for w in (a, b):
            w.set_word(2032, len(raw))
            w.set_word(2256, 128)
            w.set_word(2008, 37)
            w.set_word(800032, 0)
        self.equal(a, b, a.scan(505), b.scan(505))
        self.assertEqual(tuple(b.word(b.output, i * 8) for i in range(5)),
                         (17, 37, 800000, 32, 0))
        for w in (a, b):
            w.load(raw)
        self.equal(a, b, a.scan(506), b.scan(506))
        self.assertEqual(tuple(b.word(b.output, i * 8) for i in range(5)),
                         (17, 37, 800032, len(raw) - 32, 32))

    def test_incomplete_original_pread_still_rejects(self):
        raw = examples()["raw"]
        for returned in (0, U64 - 4, 33):
            with self.subTest(returned=returned):
                a, b = self.pair()
                for w in (a, b):
                    w.initial(raw)
                    w.set_word(2032, len(raw))
                    w.set_word(2256, 128)
                    w.set_word(2008, 37)
                    w.set_word(800032, 0)
                    w.scan(505)
                ra = a.functions["transfer"](a.request, a.output, a.state, 201, returned)
                rb = b.functions["transfer"](b.request, b.output, b.state, 201, returned)
                self.equal(a, b, ra, rb)
                self.assertEqual(b.exit_code(), 74)
                self.assertEqual(b.decoder_calls, 1)

    def test_eintr_and_partial_pread_keep_original_resumption(self):
        raw = examples()["raw"]
        a, b = self.pair()
        for w in (a, b):
            w.initial(raw)
            w.set_word(2032, len(raw))
            w.set_word(2256, 128)
            w.set_word(2008, 37)
            w.set_word(800032, 0)
            w.scan(505)
        for returned in (U64 - 3, 1, 31):
            ra = a.functions["transfer"](a.request, a.output, a.state, 201, returned)
            rb = b.functions["transfer"](b.request, b.output, b.state, 201, returned)
            self.equal(a, b, ra, rb)
            self.assertEqual(b.decoder_calls, 1)
        self.assertEqual(b.get_word(0), 506)

    def test_backref_size_extent_and_prior_order_rejections_unchanged(self):
        raw = examples()["raw"]
        for field, value in ((8, 0), (8, 65505), (16, 7), (24, 2)):
            with self.subTest(field=field, value=value):
                a, b = self.pair()
                packet = bytearray(b"HIAQAZ03" + q(128, 8, 3) + q(0))
                struct.pack_into("<Q", packet, field, value)
                for w in (a, b):
                    w.load(packet)
                    w.set_word(2032, 160)
                    w.set_word(10024, 200)
                self.equal(a, b, a.scan(502), b.scan(502))
                self.assertEqual(b.exit_code(), 74)
        for prior in (160, 161, 159, 97):
            a, b = self.pair()
            for w in (a, b):
                w.set_word(2032, 160)
                w.set_word(800032, prior)
            self.equal(a, b, a.scan(505), b.scan(505))
            self.assertEqual(b.exit_code(), 74)


if __name__ == "__main__":
    unittest.main()
