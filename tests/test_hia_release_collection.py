"""Execute collection admission and volume planning as actual B3 machine code.

The Python process supplies disjoint buffers and independent byte/hash
observations. It does not replace any product admission, hashing or layout.
"""
from pathlib import Path
from hashlib import sha256
import ctypes as C
import os
import json
import mmap
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = Path(os.environ["HIA_COLLECTION_CORE_ARTIFACTS"]) if "HIA_COLLECTION_CORE_ARTIFACTS" in os.environ else None
LIMIT = 256 << 20
WORK = 65536
BAD = (1 << 32) - 1
SPACE = BAD - 1
IDENTITY = BAD - 2
ROWS = []

def words(*values):
    return struct.pack("<" + "Q" * len(values), *values)

def volume(members, magic=None):
    body = b"".join(words(len(name), mode, len(data)) + name + data
                    for name, mode, data in members)
    if magic is None:
        magic = b"HIAREL02" if len(members) > 256 or len(body) + 24 > 128 << 20 else b"HIAREL01"
    return magic + words(len(members), 0) + body

def request(volumes):
    return b"HIASETQ1" + words(1, len(volumes), 0, *map(len, volumes),
                              *([0] * (4 - len(volumes)))) + b"".join(volumes)

def inventory(members):
    return b"HIASETP1" + words(1, len(members), 0) + b"".join(
        words(len(name), mode, size) + bytes.fromhex("ab" * 32) + name
        for name, mode, size in members)

def replace_word(raw, at, value):
    result = bytearray(raw)
    struct.pack_into("<Q", result, at, value)
    return bytes(result)

class Native:
    def __init__(self, path):
        self.raw = path.read_bytes()
        self.memory = mmap.mmap(-1, len(self.raw), prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        self.memory.write(self.raw)
        signature = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_uint64,
                               C.c_void_p, C.c_uint64, C.c_void_p, C.c_uint64)
        self.function = signature(C.addressof(C.c_char.from_buffer(self.memory)))

    def invoke(self, data, *, capacity=131072, workspace=WORK, phase=None):
        source = C.create_string_buffer(data, max(1, len(data)))
        out = C.create_string_buffer(b"\xa5" * max(1, capacity), max(1, capacity))
        work = C.create_string_buffer(b"\xa5" * WORK, WORK)
        if phase is not None:
            C.c_uint64.from_buffer(work).value = phase
        result = self.function(source, len(data), out, capacity, work, workspace)
        output = out.raw[:result] if result <= capacity else b""
        unchanged = out.raw == b"\xa5" * max(1, capacity)
        return result, output, unchanged

@unittest.skipUnless(ARTIFACTS is not None, "requires native B3 artifacts; run tools.qualify_hia_release_collection")
class CollectionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.make = Native(ARTIFACTS / "make.flat")
        cls.admit = Native(ARTIFACTS / "admit.flat")
        cls.plan = Native(ARTIFACTS / "plan.flat")
        cls.legacy = Native(ARTIFACTS / "legacy-installer.flat")
        cls.volumes = [volume([(b"a", 0o400, b"alpha"), (b"b", 0o400, b"")]),
                       volume([(b"c", 0o500, b"\x7fELF" + bytes(20)), (b"z", 0o400, b"omega")])]
        cls.frame = request(cls.volumes)
        code, cls.collection, _ = cls.make.invoke(cls.frame)
        assert code == len(cls.collection) and code < IDENTITY

    def refused(self, owner, label, raw, expected=None, **options):
        code, output, unchanged = owner.invoke(raw, **options)
        self.assertIn(code, (BAD, SPACE, IDENTITY), label)
        if expected is not None:
            self.assertEqual(code, expected, label)
        self.assertEqual(output, b"", label)
        self.assertTrue(unchanged, label)
        ROWS.append({"case": label, "refused": True, "code": code})

    def test_01_all_volume_and_member_bytes_are_bound(self):
        raw = self.collection
        header = struct.unpack_from("<8s7Q", raw)
        magic, version, nvol, nmem, manifest, total, payload, reserved = header
        self.assertEqual((magic, version, nvol, nmem, total, payload, reserved),
                         (b"HIASET01", 1, 2, 4, len(raw), 34, 0))
        cursor = manifest
        names, original_data = [], []
        for index, expected in enumerate(self.volumes):
            at, size, first, count = struct.unpack_from("<4Q", raw, 64 + index * 64)
            digest = raw[96 + index * 64:128 + index * 64]
            self.assertEqual((at, size, first, count), (cursor, len(expected), index * 2, 2))
            self.assertEqual(raw[at:at + size], expected)
            self.assertEqual(digest, sha256(expected).digest())
            cursor += size
        at = 64 + 2 * 64
        for index in range(nmem):
            n, mode, size, vol, offset = struct.unpack_from("<5Q", raw, at)
            digest = raw[at + 40:at + 72]
            name = raw[at + 72:at + 72 + n]
            body = self.volumes[vol][offset:offset + size]
            self.assertEqual(digest, sha256(body).digest())
            names.append(name); original_data.append(body)
            at += 72 + n
        self.assertEqual(at, manifest)
        self.assertEqual(names, [b"a", b"b", b"c", b"z"])
        self.assertEqual(original_data, [b"alpha", b"", b"\x7fELF" + bytes(20), b"omega"])
        code, receipt, _ = self.admit.invoke(raw)
        self.assertEqual(code, 96)
        self.assertEqual(struct.unpack_from("<8s7Q", receipt),
                         (b"HIASETS1", 1, 2, 4, len(raw), 34, manifest, 0))
        self.assertEqual(receipt[64:], sha256(raw).digest())
        ROWS.append({"case": "whole-set-exact-byte-roundtrip", "passed": True,
                     "bytes": len(raw), "sha256": sha256(raw).hexdigest()})

    def test_02_every_byte_mutation_is_refused(self):
        for index in range(len(self.collection)):
            data = bytearray(self.collection); data[index] ^= 1
            self.refused(self.admit, "single-byte-" + str(index), bytes(data))

    def test_03_missing_extra_reordered_volumes_fail_closed(self):
        for length in (0, 1, 7, 8, 24, 63, 64, 127, 128,
                       len(self.collection) - 1, len(self.collection) - len(self.volumes[-1])):
            self.refused(self.admit, "truncated-" + str(length), self.collection[:length])
        self.refused(self.admit, "trailing-byte", self.collection + b"\0")
        self.refused(self.make, "missing-volume", self.frame[:-len(self.volumes[-1])])
        self.refused(self.make, "reordered-volumes", request(self.volumes[::-1]))
        self.refused(self.make, "duplicate-name", request([
            volume([(b"a", 0o400, b"one")]), volume([(b"a", 0o400, b"two")])]))
        self.refused(self.make, "unsorted-volume", request([
            volume([(b"b", 0o400, b"1"), (b"a", 0o400, b"2")])]))

    def test_04_existing_volume_domain_is_preserved(self):
        self.refused(self.make, "noncanonical-extended-magic",
                     request([volume([(b"a", 0o400, b"")], b"HIAREL02")]))
        for mode in (0, 0o600, 0o777, (1 << 64) - 1):
            self.refused(self.make, "bad-mode-" + str(mode),
                         request([volume([(b"a", mode, b"x")])]))
        for name in (b"", b".", b"../a", b"/a", b"a/b", b"a\0b", b"a" * 128):
            self.refused(self.make, "bad-name-" + name.hex(),
                         request([volume([(name, 0o400, b"x")])]))
        names = [(("a%03d" % i).encode(), 0o400, b"") for i in range(384)]
        for count in (1, 256, 257, 384):
            frame = request([volume(names[:count])])
            code, collection, _ = self.make.invoke(frame)
            self.assertEqual(code, len(collection))
            self.assertLess(code, IDENTITY)
            result, _, _ = self.admit.invoke(collection)
            self.assertEqual(result, 96)
        larger = [(("a%03d" % i).encode(), 0o400, b"") for i in range(401)]
        for count in (385, 389, 400):
            code, collection, _ = self.make.invoke(request([volume(larger[:384]), volume(larger[384:count])]))
            self.assertEqual(code, len(collection))
            self.assertEqual(self.admit.invoke(collection)[0], 96)
        self.refused(self.make, "aggregate-401-members",
                     request([volume(larger[:200]), volume(larger[200:])]))
        self.refused(self.make, "volume-385-members",
                     request([volume(names + [(b"z999", 0o400, b"")])]))
        self.refused(self.make, "above-original-volume-byte-bound",
                     replace_word(self.frame, 32, LIMIT + 1))
        self.refused(self.make, "four-slot-length-overflow",
                     replace_word(self.frame, 32, (1 << 64) - 1))

    def test_05_view_capacity_and_state_rejections(self):
        self.refused(self.make, "make-output-bound", self.frame,
                     expected=SPACE, capacity=len(self.collection) - 1)
        self.refused(self.admit, "admit-output-bound", self.collection,
                     expected=SPACE, capacity=95)
        for work in (0, WORK - 1, WORK + 1):
            self.refused(self.make, "make-work-" + str(work), self.frame, workspace=work)
            self.refused(self.admit, "admit-work-" + str(work), self.collection, workspace=work)
        for at, value in ((8, 0), (8, 2), (16, 0), (16, 5), (24, 1), (48, 1), (56, 1)):
            self.refused(self.make, "request-field-%d-%d" % (at, value),
                         replace_word(self.frame, at, value))

    def test_06_native_partition_exact_boundaries(self):
        def check(label, members, expected):
            raw = inventory(members)
            code, result, _ = self.plan.invoke(raw)
            self.assertEqual(code, 64 + 32 * len(expected))
            self.assertEqual(struct.unpack_from("<8s3Q", result),
                             (b"HIASPLN1", 1, len(expected), len(members)))
            self.assertEqual(result[32:64], sha256(raw).digest())
            actual = [struct.unpack_from("<4Q", result, 64 + i * 32) for i in range(len(expected))]
            self.assertEqual(actual, expected)
            ROWS.append({"case": label, "passed": True, "volumes": len(expected)})
        named = [(("a%03d" % i).encode(), 0o400, 0) for i in range(401)]
        check("split-at-384-members", named[:400], [(0, 384, 24+28*384, 0), (384, 16, 24+28*16, 0)])
        self.refused(self.plan, "over-400-aggregate", inventory(named))
        size = LIMIT - 49
        check("exact-256MiB-volume", [(b"a", 0o400, size)], [(0, 1, LIMIT, size)])
        check("one-byte-beyond-volume-needs-second", [(b"a", 0o400, size), (b"b", 0o400, 0)],
              [(0, 1, LIMIT, size), (1, 1, 49, 0)])
        check("all-four-volumes", [(bytes([97+i]), 0o400, size) for i in range(4)],
              [(i, 1, LIMIT, size) for i in range(4)])
        self.refused(self.plan, "fifth-volume",
                     inventory([(bytes([97+i]), 0o400, size) for i in range(5)]))
        self.refused(self.plan, "single-member-exceeds-legacy-volume",
                     inventory([(b"a", 0o400, size + 1)]))
        self.refused(self.plan, "u64-member-size",
                     inventory([(b"a", 0o400, (1 << 64) - 1)]))
        self.refused(self.plan, "plan-output-bound",
                     inventory([(b"a", 0o400, 0)]), expected=SPACE, capacity=95)

    def test_07_old_native_installer_explicitly_refuses_new_magic(self):
        for raw in (self.collection, b"HIASET01" + self.volumes[0][8:]):
            code, _, unchanged = self.legacy.invoke(raw, capacity=512, phase=2)
            self.assertEqual(code, 16)
            self.assertTrue(unchanged)
        code, _, _ = self.legacy.invoke(self.volumes[0], capacity=512, phase=2)
        self.assertEqual(code, 0)
        region = mmap.mmap(-1, LIMIT + 1)
        try:
            src = (C.c_ubyte * 1).from_buffer(region)
            out = C.create_string_buffer(512); work = C.create_string_buffer(WORK)
            C.c_uint64.from_buffer(work).value = 2
            code = self.legacy.function(C.addressof(src), LIMIT + 1, out, 512, work, WORK)
            self.assertEqual(code, 16)
            del src
        finally:
            region.close()
        ROWS.append({"case": "unchanged-legacy-reader-domain", "passed": True})

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CollectionNativeTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {"schema": "hepta.hia.release-collection-component.v1",
              "passed": result.wasSuccessful(), "tests": result.testsRun,
              "actual_b3_machine_code": True, "whole_release_qualified": False,
              "source_set": {p.name: sha256(p.read_bytes()).hexdigest()
                             for p in (ROOT / "examples/hia_bootstrap").glob("release_collection_*.hepta")},
              "images": {p.name: sha256(p.read_bytes()).hexdigest() for p in ARTIFACTS.glob("*.flat")},
              "cases": ROWS}
    (ARTIFACTS / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    raise SystemExit(not result.wasSuccessful())
