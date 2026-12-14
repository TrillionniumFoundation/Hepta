"""Independent small wire fixtures for the native collection readback observer."""
from hashlib import sha256
import struct
import unittest
from tools.hia_native_cold_chain import collection_members, package_members, admit_release_plan, pin


def volume(entries, *, magic=b"HIAREL01"):
    raw = bytearray(struct.pack("<8s2Q", magic, len(entries), 0))
    rows = []
    for name, mode, payload in entries:
        name = name.encode("ascii")
        raw.extend(struct.pack("<3Q", len(name), mode, len(payload)))
        raw.extend(name)
        offset = len(raw)
        raw.extend(payload)
        rows.append((name, mode, len(payload), offset, sha256(payload).digest()))
    return bytes(raw), rows


def collection(groups):
    packages = [volume(group) for group in groups]
    count = sum(len(rows) for unused, rows in packages)
    manifest_size = 64 + len(packages) * 64 + sum(
        72 + len(row[0]) for unused, rows in packages for row in rows)
    total = manifest_size + sum(len(raw) for raw, unused in packages)
    payload = sum(row[2] for unused, rows in packages for row in rows)
    raw = bytearray(struct.pack("<8s7Q", b"HIASET01", 1, len(packages), count,
                                manifest_size, total, payload, 0))
    at, first = manifest_size, 0
    for package, rows in packages:
        raw.extend(struct.pack("<4Q", at, len(package), first, len(rows)))
        raw.extend(sha256(package).digest())
        at += len(package)
        first += len(rows)
    for number, (package, rows) in enumerate(packages):
        for name, mode, size, offset, digest in rows:
            raw.extend(struct.pack("<5Q", len(name), mode, size, number, offset))
            raw.extend(digest)
            raw.extend(name)
    for package, unused in packages:
        raw.extend(package)
    assert len(raw) == total
    return bytes(raw)


def word(raw, at, value):
    changed = bytearray(raw)
    struct.pack_into("<Q", changed, at, value)
    return bytes(changed)


class NativeCollectionReadbackTests(unittest.TestCase):
    def setUp(self):
        self.groups = [[("a", 0o500, b"ELF fixture"), ("empty", 0o400, b"")],
                       [("z", 0o400, b"last complete data")]]
        self.raw = collection(self.groups)

    def reject(self, raw):
        with self.assertRaises(ValueError):
            collection_members(raw, sha256(raw).hexdigest())

    def test_total_domain_is_distinct_from_single_volume_limit(self):
        rows = [("x%03d" % i, 0o400, bytes([i % 256])) for i in range(401)]
        for count in (384, 385, 389, 400):
            wire = collection([rows[:200], rows[200:count]])
            members, report = collection_members(wire, sha256(wire).hexdigest())
            self.assertEqual((len(members), report["members"]), (count, count))
        self.reject(collection([rows[:200], rows[200:]]))

    def test_two_volumes_have_exact_global_members_absolute_offsets_and_all_pins(self):
        members, observed = collection_members(self.raw, sha256(self.raw).hexdigest())
        self.assertEqual(list(members), ["a", "empty", "z"])
        self.assertEqual(observed["volumes"], 2)
        self.assertEqual(observed["members"], 3)
        self.assertEqual(observed["payload_bytes"], sum(len(p) for g in self.groups for _, _, p in g))
        for name, mode, payload in (entry for group in self.groups for entry in group):
            row = members[name]
            self.assertEqual(row["mode"], mode)
            self.assertEqual(row["bytes"], len(payload))
            self.assertEqual(row["sha256"], sha256(payload).hexdigest())
            self.assertEqual(self.raw[row["offset"]:row["offset"] + row["bytes"]], payload)
        for row in observed["volume_rows"]:
            self.assertEqual(sha256(self.raw[row["offset"]:row["offset"] + row["bytes"]]).hexdigest(),
                             row["sha256"])

    def test_native_outer_receipt_digest_is_required_independently(self):
        for digest in ("0" * 64, "", "f" * 63, "A" * 64, None):
            with self.subTest(digest=digest):
                with self.assertRaises(ValueError):
                    collection_members(self.raw, digest)

    def test_header_counts_extents_and_reserved_word_are_bound(self):
        for at, value in ((8, 2), (16, 0), (16, 5), (24, 0), (24, 385),
                          (32, 131073), (32, 64), (40, len(self.raw) - 1),
                          (48, 0), (56, 1)):
            with self.subTest(at=at, value=value):
                self.reject(word(self.raw, at, value))
        self.reject(b"HIASET02" + self.raw[8:])

    def test_descriptor_gaps_aliases_ranges_and_member_partitions_are_rejected(self):
        second = 64 + 64
        start = struct.unpack_from("<Q", self.raw, second)[0]
        for at, value in ((64, 0), (72, 268435457), (second, start - 1),
                          (second, start + 1), (second + 16, 0),
                          (second + 16, 3), (second + 24, 0)):
            with self.subTest(at=at, value=value):
                self.reject(word(self.raw, at, value))

    def test_each_volume_digest_is_checked_after_the_outer_digest(self):
        for descriptor in (64, 128):
            changed = bytearray(self.raw)
            changed[descriptor + 32] ^= 1
            self.reject(bytes(changed))

    def test_each_member_digest_is_independent_of_the_volume_digest(self):
        cursor = 64 + 2 * 64
        for group in self.groups:
            for name, unused_mode, unused_payload in group:
                changed = bytearray(self.raw)
                changed[cursor + 40] ^= 1
                self.reject(bytes(changed))
                cursor += 72 + len(name)

    def test_manifest_cannot_repoint_resize_rename_or_change_a_member_mode(self):
        row = 64 + 2 * 64
        for at, value in ((row, 2), (row + 8, 0o400), (row + 16, 1),
                          (row + 24, 1), (row + 32, 0)):
            with self.subTest(at=at, value=value):
                self.reject(word(self.raw, at, value))
        changed = bytearray(self.raw)
        changed[row + 72] = ord("b")
        self.reject(bytes(changed))

    def test_noncanonical_legacy_magic_remains_rejected_inside_collections(self):
        changed = bytearray(self.raw)
        start, size = struct.unpack_from("<2Q", changed, 64)
        changed[start:start + 8] = b"HIAREL02"
        changed[96:128] = sha256(changed[start:start + size]).digest()
        self.reject(bytes(changed))

    def test_duplicate_or_unsorted_cross_volume_names_are_rejected(self):
        for groups in ([[("a", 0o400, b"x")], [("a", 0o400, b"y")]],
                       [[("z", 0o400, b"x")], [("a", 0o400, b"y")]],
                       [[("../escape", 0o400, b"x")]]):
            with self.subTest(groups=groups):
                self.reject(collection(groups))

    def test_all_bytes_and_all_declared_members_must_be_covered(self):
        self.reject(self.raw[:-1])
        extra = word(self.raw + b"unclaimed", 40, len(self.raw) + 9)
        self.reject(extra)
        self.reject(word(self.raw, 24, 2))
        self.reject(word(self.raw, 24, 4))

    def test_the_maximum_four_volume_count_is_accepted_without_widening_legacy(self):
        raw = collection([[(name, 0o400, name.encode())] for name in ("a", "b", "c", "d")])
        members, observed = collection_members(raw, sha256(raw).hexdigest())
        self.assertEqual(list(members), ["a", "b", "c", "d"])
        self.assertEqual(observed["volumes"], 4)
        with self.assertRaises(AssertionError):
            package_members(raw)
        old, unused = volume([("a", 0o400, b"old")])
        self.assertEqual(package_members(old)["a"]["sha256"], sha256(b"old").hexdigest())
        self.reject(old)


class ReleaseProfilePlanTests(unittest.TestCase):
    def test_auto_and_explicit_profiles_use_the_captured_plan(self):
        for raw, declared in (
            (b'{"stages":[]}', "package"),
            (b'{"release_format":"package","stages":[]}', "package"),
            (b'{"release_format":"collection","stages":[]}', "collection"),
        ):
            for request in ("auto", declared):
                plan, selected = admit_release_plan(raw, pin(raw), request)
                self.assertEqual(selected, declared)
                self.assertEqual(plan["stages"], [])
            other = "package" if declared == "collection" else "collection"
            with self.assertRaises(AssertionError):
                admit_release_plan(raw, pin(raw), other)

    def test_unknown_and_duplicate_plan_profiles_are_refused(self):
        for raw in (
            b'{"release_format":"unknown"}',
            b'{"release_format":null}',
            b'{"release_format":true}',
            b'{"release_format":["collection"]}',
            b'{"release_format":"package","release_format":"collection"}',
            b'["collection"]',
        ):
            with self.subTest(raw=raw), self.assertRaises(AssertionError):
                admit_release_plan(raw, pin(raw))
        raw = b'{"release_format":"collection"}'
        for request in ("unknown", None, True):
            with self.subTest(request=request), self.assertRaises(AssertionError):
                admit_release_plan(raw, pin(raw), request)

    def test_explicit_request_cannot_override_changed_plan_bytes(self):
        original = b'{"release_format":"package"}'
        changed = b'{"release_format":"collection"}'
        for request in ("auto", "collection"):
            with self.subTest(request=request), self.assertRaises(AssertionError):
                admit_release_plan(changed, pin(original), request)
        with self.assertRaises(AssertionError):
            admit_release_plan(bytearray(original), pin(original))
        with self.assertRaises(AssertionError):
            admit_release_plan(original, {"sha256": sha256(original).hexdigest()})


if __name__ == "__main__":
    unittest.main()
