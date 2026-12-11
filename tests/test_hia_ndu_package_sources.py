"""Keep the fixed NDU source domain complete before native wheel admission.

These host controls exercise source staging and framing only.  Native policy,
whole wheel construction and installed behavior have separate real gates.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from tools.hia_ndu_package import CONTRACTS, MEMBERS, package_input, source_members
from tests.test_hia_package_resource_inventory import resource_admission

ROOT = Path(__file__).resolve().parents[1]


class NduPackageSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pins = {}
        for name, expected in CONTRACTS:
            raw = (ROOT / name).read_bytes()
            if sha256(raw).hexdigest() != expected:
                raise AssertionError("fixed original NDU contract changed: " + name)
            for source, pin in json.loads(raw)["source_files"].items():
                if source in pins and pins[source] != pin:
                    raise AssertionError("original NDU source disagreement")
                pins[source] = pin
        if len(pins) != 89:
            raise AssertionError("expected the complete original 89-source domain")
        pins.update(CONTRACTS)
        cls.pins = pins
        cls.captured = {name: (ROOT / name).read_bytes() for name in pins}
        if len(pins) != 91 or any(sha256(raw).hexdigest() != pins[name]
                                 for name, raw in cls.captured.items()):
            raise AssertionError("fixed NDU source bytes differ")
        cls.files = {"hepta/_data/" + name: raw for name, raw in cls.captured.items()}
        # These values exercise only the unchanged host frame constructor.
        # They deliberately do not claim to be qualified native products.
        cls.unqualified_products = {
            row[1]: b"UNQUALIFIED_FRAME_ONLY:" + row[1].encode() for row in MEMBERS
        }

    def test_complete_source_stage_preserves_inputs_and_excludes_unknowns(self):
        captured = {**self.captured, "not-a-contract-source": b"unrelated"}
        existing = {"hepta/unrelated.py": b"unchanged"}
        before = captured.copy(), existing.copy()
        self.assertEqual(source_members(captured, existing), self.files)
        self.assertEqual((captured, existing), before)

    def test_matching_existing_sources_are_preserved(self):
        existing = {**self.files, "hepta/unrelated.py": b"unchanged"}
        before = existing.copy()
        self.assertEqual(source_members(self.captured, existing), {})
        self.assertEqual(existing, before)

    def test_each_required_captured_source_must_be_present(self):
        for name in sorted(self.captured):
            with self.subTest(source=name):
                captured = self.captured.copy()
                del captured[name]
                existing = {}
                with self.assertRaises(ValueError):
                    source_members(captured, existing)
                self.assertEqual(existing, {})

    def test_each_required_captured_source_must_be_exact_immutable_bytes(self):
        for name in sorted(self.captured):
            for changed in (self.captured[name] + b"\n", bytearray(self.captured[name])):
                with self.subTest(source=name, type=type(changed).__name__):
                    captured = self.captured.copy()
                    captured[name] = changed
                    existing = {}
                    with self.assertRaises(ValueError):
                        source_members(captured, existing)
                    self.assertEqual(existing, {})

    def test_conflicting_existing_source_is_never_replaced(self):
        for name in sorted(self.captured):
            with self.subTest(source=name):
                key = "hepta/_data/" + name
                existing = {key: self.captured[name] + b"\n"}
                before = existing.copy()
                with self.assertRaisesRegex(ValueError, "existing NDU package source differs"):
                    source_members(self.captured, existing)
                self.assertEqual(existing, before)

    def test_original_setup_subset_requires_the_explicit_complete_stage(self):
        declared = set(resource_admission(ROOT))
        before = {key: raw for key, raw in self.files.items()
                  if key.removeprefix("hepta/_data/") in declared}
        self.assertEqual(len(before), 22)
        self.assertNotIn("hepta/_data/docs/HIA_NATIVE_NDU_RANK_BUILD.json", before)
        with self.assertRaisesRegex(ValueError, "wheel omits or changes an original NDU contract"):
            package_input(self.unqualified_products, before)
        original = before.copy()
        additions = source_members(self.captured, before)
        self.assertEqual(len(additions), 69)
        self.assertEqual(before, original)
        files = {**before, **additions}
        wire = package_input(self.unqualified_products, files)
        self.assertEqual(struct.unpack_from("<8s3Q", wire), (b"HIANDUI1", 1, 99, len(wire)))
        at, rows = 32, []
        for ordinal in range(99):
            index, name_size, size = struct.unpack_from("<3Q", wire, at)
            self.assertEqual(index, ordinal)
            at += 24
            name = wire[at:at + name_size].decode()
            at += name_size
            value = wire[at:at + size]
            at += size
            rows.append((name, value))
        self.assertEqual(at, len(wire))
        self.assertEqual(len(dict(rows)), 99)
        self.assertEqual(dict(rows), {**self.unqualified_products, **self.files})

    def test_unchanged_frame_guard_still_refuses_every_missing_or_changed_source(self):
        for key in sorted(self.files):
            with self.subTest(source=key, change="missing"):
                files = self.files.copy()
                del files[key]
                with self.assertRaises(ValueError):
                    package_input(self.unqualified_products, files)
            with self.subTest(source=key, change="changed"):
                files = self.files.copy()
                files[key] += b"\n"
                with self.assertRaises(ValueError):
                    package_input(self.unqualified_products, files)

    def test_all_fixed_source_resources_are_in_the_actual_explicit_manifest(self):
        lines = (ROOT / "MANIFEST.in").read_text().splitlines()
        declared = [line.removeprefix("include ") for line in lines
                    if line.startswith("include ")]
        for name in self.pins:
            with self.subTest(source=name):
                self.assertEqual(declared.count(name), 1)
                self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), self.pins[name])


class NduPackageHostSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = "hepta/hia_ndu_native_policy.py"
        cls.key = "hepta/_data/" + cls.name
        cls.raw = (ROOT / cls.name).read_bytes()

    def test_host_self_source_uses_the_actual_packaged_module_bytes(self):
        from tools.hia_ndu_package import host_source_members
        captured = {self.name: self.raw, "unrelated.py": b"not a member"}
        existing = {self.name: self.raw, "hepta/unrelated.py": b"unchanged"}
        before = captured.copy(), existing.copy()
        self.assertEqual(host_source_members(captured, existing), {self.key: self.raw})
        self.assertEqual((captured, existing), before)

    def test_host_self_source_requires_present_immutable_capture(self):
        from tools.hia_ndu_package import host_source_members
        for captured in ({}, {self.name: bytearray(self.raw)}):
            with self.subTest(captured_type=type(captured.get(self.name)).__name__):
                existing = {self.name: self.raw}
                before = existing.copy()
                with self.assertRaises(ValueError):
                    host_source_members(captured, existing)
                self.assertEqual(existing, before)

    def test_host_self_source_requires_the_matching_ordinary_module(self):
        from tools.hia_ndu_package import host_source_members
        captured = {self.name: self.raw}
        for existing in ({}, {self.name: self.raw + b"\n"},
                         {self.name: bytearray(self.raw)}):
            with self.subTest(module_type=type(existing.get(self.name)).__name__):
                before = existing.copy()
                with self.assertRaisesRegex(ValueError, "packaged NDU policy module differs"):
                    host_source_members(captured, existing)
                self.assertEqual(existing, before)

    def test_existing_host_self_source_cannot_be_replaced(self):
        from tools.hia_ndu_package import host_source_members
        captured = {self.name: self.raw}
        exact = {self.name: self.raw, self.key: self.raw}
        self.assertEqual(host_source_members(captured, exact), {})
        for bad in (self.raw + b"\n", bytearray(self.raw)):
            existing = {self.name: self.raw, self.key: bad}
            before = existing.copy()
            with self.assertRaisesRegex(ValueError, "packaged NDU policy self-source differs"):
                host_source_members(captured, existing)
            self.assertEqual(existing, before)

    def test_host_self_source_is_outside_the_unchanged_native_99_records(self):
        from tools.hia_ndu_package import host_source_members
        captured = {}
        for name, pin in CONTRACTS:
            raw = (ROOT / name).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), pin)
            captured[name] = raw
            for source in json.loads(raw)["source_files"]:
                captured[source] = (ROOT / source).read_bytes()
        files = source_members(captured, {})
        self.assertEqual(len(files), 91)
        self.assertNotIn(self.key, files)
        products = {row[1]: b"UNQUALIFIED_FRAME_ONLY:" + row[1].encode() for row in MEMBERS}
        native_frame = package_input(products, files)
        files[self.name] = self.raw
        files.update(host_source_members({self.name: self.raw}, files))
        self.assertEqual(package_input(products, files), native_frame)
        self.assertEqual(struct.unpack_from("<8s3Q", native_frame),
                         (b"HIANDUI1", 1, 99, len(native_frame)))


def load_tests(loader, suite, pattern):
    """Keep one original setup comparison in its complete public data domain."""
    from tests.hia_ndu_package_historical_controls import historical_package_suite
    return historical_package_suite(suite, globals())


if __name__ == "__main__":
    unittest.main()
