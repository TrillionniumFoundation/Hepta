"""Pure data and ordinary-file controls; no compiler, model or kernel execution."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import random
import struct
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("kernel_profile_subject",
                                             ROOT / "tools/hia_kernel_package_profile.py")
profile = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = profile
SPEC.loader.exec_module(profile)


def deadline():
    return time.monotonic_ns() + 5_000_000_000


def neutral_collection():
    # A three-byte ordinary-data member. This parser fixture is never a
    # PackageReadback, native product, 2a package or authentic parent.
    name, data, mode = b"neutral.txt", b"abc", 0o400
    volume = (struct.pack("<8s2Q", b"HIAREL01", 1, 0)
              + struct.pack("<3Q", len(name), mode, len(data)) + name + data)
    relative = 24 + 24 + len(name)
    manifest_size = 64 + 64 + 72 + len(name)
    header = struct.pack("<8s7Q", b"HIASET01", 1, 1, 1, manifest_size,
                         manifest_size + len(volume), len(data), 0)
    volume_row = struct.pack("<4Q", manifest_size, len(volume), 0, 1) + sha256(volume).digest()
    member_row = struct.pack("<5Q", len(name), mode, len(data), 0, relative) + sha256(data).digest() + name
    return header + volume_row + member_row + volume


class InventoryControls(unittest.TestCase):
    def test_complete_old_keys_and_new_cpp_are_retained(self):
        rows = profile.inventory()
        self.assertEqual(len(rows), 2489)
        self.assertEqual(len({tuple(row["key"]) for row in rows}), 2489)
        self.assertEqual(sum(row["arm"] == "cpp" for row in rows), 208)
        self.assertEqual(sum(row["phase"] == "legacy-v6" and row["arm"] != "cpp" for row in rows), 763)
        self.assertEqual(sum(row["phase"] == "controlled-layout" and row["arm"] != "cpp" for row in rows), 1518)

    def test_deleting_cpp_recovers_original_legacy_shuffle(self):
        old = profile.legacy_inventory()
        random.Random(20261119).shuffle(old)
        observed = [(row["mode"], row["arm"], row["length"]) for row in profile.inventory()
                    if row["phase"] == "legacy-v6" and row["arm"] != "cpp"]
        self.assertEqual(observed, old)

    def test_fixed_original_controlled_order_and_layouts(self):
        expected = []
        for mode, arm, length in profile.legacy_inventory():
            if mode == "scalar":
                continue
            for gap, order in ([(g, o) for g in (131072, 131136) for o in ("src-low", "src-high")]
                               if mode == "copy" else [(131072, "src-low")]):
                layout = "phase0-reduction" if mode != "copy" else f"phase0-gap{gap}-{order}"
                expected.append((mode, arm, length, layout, gap, order))
        random.Random(20261119).shuffle(expected)
        observed = [(r["mode"], r["arm"], r["length"], r["layout"], r["gap"], r["address_order"])
                    for r in profile.inventory() if r["phase"] == "controlled-layout" and r["arm"] != "cpp"]
        self.assertEqual(observed, expected)

    def test_cpp_has_every_original_rust_workload_and_layout(self):
        rows = profile.inventory()
        key = lambda r: (r["phase"], r["mode"], r["length"], r["layout"], r["gap"], r["address_order"])
        self.assertEqual({key(r) for r in rows if r["arm"] == "cpp"},
                         {key(r) for r in rows if r["arm"] == "rust"})

    def test_fixed_calls_samples_and_warmups(self):
        for row in profile.inventory():
            expected = (10000000 if row["mode"] == "scalar" else 100000 if row["length"] <= 257
                        else 10000 if row["length"] <= 4097 else 1000)
            self.assertEqual(row["calls_per_batch"], expected)
            self.assertEqual((row["samples_per_case"], row["warmup_batches"]), (21, 3))
        self.assertEqual((profile.COMMAND_SECONDS, profile.CLEANUP_SECONDS,
                          profile.NATIVE_PROOF_MILLISECONDS), (120, 3, 10000))

    def test_unsupported_profiles_keep_their_original_rows(self):
        report = profile.initial_report()
        self.assertEqual(report["denominator"], 2489)
        failed = [r for r in report["cases"] if r["status"] == "UNSUPPORTED_NATIVE_PROFILE"]
        self.assertTrue(failed)
        self.assertTrue(all(r["attempt"] is None and r["samples"] == [] and r["costs"] is None for r in failed))
        self.assertEqual({r["arm"] for r in failed if r["mode"] != "scalar"},
                         {"direct-packed-u32", "verified-sse2-16", "verified-avx2-128",
                          "verified-avx512-256", "verified-avx2-copy-byte-tail",
                          "verified-avx512-copy-byte-tail", "verified-avx2-bounded-one",
                          "verified-avx512-bounded-one"})

    def test_initial_report_has_no_performance_or_whole_cost_claim(self):
        report = profile.initial_report()
        self.assertFalse(report["complete"])
        self.assertEqual(report["status"], "UNSETTLED")
        for key in ("primary_comparison_domain", "model_cost", "measurement_cost", "verification_cost",
                    "preparation_cost", "deployment_cost", "observer_cost", "complete_economic_cost"):
            self.assertIsNone(report[key])
        self.assertTrue(report["no_authority"])

    def test_routes_do_not_relabel_old_tail_profiles(self):
        for isa in ("avx2", "avx512"):
            for mode in ("sum", "zero"):
                self.assertEqual(profile.native_route(mode, "verified-" + isa + "-bounded-tail")["profile"],
                                 "bounded-tail")
                self.assertFalse(profile.native_route(mode, "verified-" + isa + "-bounded-one")["available_in_source"])
            self.assertEqual(profile.native_route("copy", "verified-" + isa + "-copy-endpoints-fast")["profile"],
                             "endpoints-fast")

    def test_unknown_modes_arms_and_bool_lengths_rejected(self):
        for mode, arm in (("future", "rust"), ("scalar", "unregistered"), ("sum", "verified-foo")):
            with self.assertRaises(profile.ProfileError):
                profile.native_route(mode, arm)
        with self.assertRaises(profile.ProfileError):
            profile.span_calls(True)


class PrimaryDomainControls(unittest.TestCase):
    def observed(self, **changes):
        row = {"cpu": 4, "max_leaf": 7, "ecx": 469762048, "xcr0": 230,
               "ebx": 1073807360 | 32}
        row.update(changes)
        return [row]

    def test_native_cpu_rule_all_three_levels(self):
        self.assertEqual(profile.highest_common_isa(self.observed(), [4]), "avx512")
        self.assertEqual(profile.highest_common_isa(self.observed(xcr0=6), [4]), "avx2")
        self.assertEqual(profile.highest_common_isa(self.observed(ecx=0), [4]), "sse2")

    def test_os_vector_state_not_implied_by_cpu_feature_bit(self):
        self.assertEqual(profile.highest_common_isa(self.observed(xcr0=0), [4]), "sse2")
        self.assertEqual(profile.highest_common_isa(self.observed(xcr0=6), [4]), "avx2")

    def test_cpu_observations_are_complete_exact_integer_fields(self):
        for changes in ({"cpu": True}, {"max_leaf": True}, {"ebx": -1}, {"xcr0": 1 << 64}):
            with self.assertRaises(profile.ProfileError):
                profile.highest_common_isa(self.observed(**changes), [4])
        with self.assertRaises(profile.ProfileError):
            profile.highest_common_isa(self.observed(), [3])
        with self.assertRaises(profile.ProfileError):
            profile.highest_common_isa([], [4])
        with self.assertRaises(profile.ProfileError):
            profile.highest_common_isa(self.observed(), [4, 5])

    def test_primary_domain_fixed_before_timings_and_has_all_208_workloads(self):
        for isa in ("sse2", "avx2", "avx512"):
            keys = profile.primary_keys(isa)
            self.assertEqual(len(keys), len({tuple(k) for k in keys}))
            self.assertEqual(len(keys), 208)
            self.assertTrue(all("bounded-one" not in key[2] for key in keys))
            if isa == "avx512":
                self.assertFalse(any("avx2" in key[2] or "sse2" in key[2] for key in keys))

    def test_unknown_isa_does_not_select_favorable_rows(self):
        with self.assertRaises(profile.ProfileError):
            profile.primary_keys("native")


class CommandControls(unittest.TestCase):
    def case(self, arm):
        return next(r for r in profile.inventory() if r["arm"] == arm)

    def test_actual_cpp_compiler_route_has_cpp17_and_no_python_emitter(self):
        command = profile.command_for(self.case("cpp"), source=Path("/source/reference.cpp"),
                                      output=Path("/result/reference-cpp.so"), compiler=Path("/tools/g++"))
        self.assertEqual(command, ["/tools/g++", "-O3", "-march=native", "-fPIC", "-shared", "-std=c++17",
                                   "/source/reference.cpp", "-o", "/result/reference-cpp.so"])

    def test_rust_original_flags_are_not_weakened(self):
        command = profile.command_for(self.case("rust"), source="/source/reference.rs",
                                      output="/result/reference-rust.so", compiler="/tools/rustc")
        self.assertEqual(command, ["/tools/rustc", "--crate-type", "cdylib", "--edition=2021", "-C",
                                   "opt-level=3", "-C", "target-cpu=native", "-C", "panic=abort",
                                   "/source/reference.rs", "-o", "/result/reference-rust.so"])

    def test_original_c_flags_remain_native_optimized(self):
        command = profile.command_for(self.case("c"), source="/source/reference.c",
                                      output="/result/reference-c.so", compiler="/tools/gcc")
        self.assertEqual(command[1:5], ["-O3", "-march=native", "-fPIC", "-shared"])

    def test_plain_json_and_booleans_cannot_authorize_native_launch(self):
        for fake in ({"complete": True, "members": 369}, True, None):
            with self.assertRaises(profile.ProfileError):
                profile.command_for(self.case("scalar-verified"), source="/source/madd.hepta",
                                    output="/result/scalar.so", package=fake)

    def test_case_replacement_and_missing_cpp_row_are_rejected(self):
        changed = deepcopy(self.case("cpp"))
        changed["length"] = 5
        with self.assertRaises(profile.ProfileError):
            profile.command_for(changed, source="/source/x.cpp", output="/result/x.so", compiler="/tools/g++")

    def test_unsupported_profile_cannot_launch_an_alternative(self):
        for arm in ("direct-packed-u32", "verified-sse2-16", "verified-avx512-bounded-one"):
            with self.assertRaises(profile.ProfileError):
                profile.command_for(self.case(arm), source="/source/kernel.hepta",
                                    output="/result/kernel.so", package={"complete": True})

    def test_paths_are_absolute_distinct_and_nontraversing(self):
        for source, output in (("relative.cpp", "/result/x.so"), ("/x/../x.cpp", "/result/x.so"),
                               ("/x.cpp", "/x.cpp")):
            with self.assertRaises(profile.ProfileError):
                profile.command_for(self.case("cpp"), source=source, output=output, compiler="/tools/g++")


class CollectionControls(unittest.TestCase):
    def parse(self, raw):
        return profile.collection_members(raw, sha256(raw).hexdigest())

    def test_complete_neutral_parser_fixture_has_exact_offset_and_payload_pin(self):
        raw = neutral_collection()
        rows, collection = self.parse(raw)
        self.assertEqual(set(rows), {"neutral.txt"})
        row = rows["neutral.txt"]
        self.assertEqual(raw[row["offset"]:row["offset"] + row["bytes"]], b"abc")
        self.assertEqual((row["mode"], row["sha256"]), (0o400, sha256(b"abc").hexdigest()))
        self.assertEqual(collection["members"], 1)

    def test_changed_volume_digest_is_rejected_even_with_recomputed_whole_digest(self):
        raw = bytearray(neutral_collection())
        raw[-1] ^= 1
        with self.assertRaises(ValueError):
            self.parse(bytes(raw))

    def test_changed_manifest_member_digest_is_rejected(self):
        raw = bytearray(neutral_collection())
        raw[128 + 40] ^= 1
        with self.assertRaises(ValueError):
            self.parse(bytes(raw))

    def test_truncation_and_trailing_bytes_cannot_become_complete(self):
        raw = neutral_collection()
        for changed in (raw[:-1], raw + b"x"):
            with self.assertRaises(ValueError):
                self.parse(changed)

    def test_matching_counts_without_original_package_bytes_do_not_mint_capability(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "not-the-original-package"
            package.write_bytes(neutral_collection())
            os.chmod(package, 0o400)
            depot = Path(tmp) / "depot"
            depot.mkdir()
            with self.assertRaises(profile.ProfileError):
                profile.read_package(package, depot, deadline_ns=deadline())

    def test_constructor_cannot_take_a_serialized_inventory(self):
        with self.assertRaises(profile.ProfileError):
            profile.PackageReadback(None, {"complete": True}, {}, Path("/tmp"), {})


class PhysicalControls(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.path = self.root / "ordinary-data"
        self.path.write_bytes(b"original complete data")
        os.chmod(self.path, 0o400)
        self.reader = profile._Physical()

    def tearDown(self):
        self.reader.close()
        self.directory.cleanup()

    def capture(self):
        return self.reader.capture(self.path, 1024, deadline(), expected=profile.pin(self.path.read_bytes()),
                                   mode=0o400, retain=True)

    def test_original_plain_file_fully_reread_with_real_operation_endpoints(self):
        self.assertEqual(self.capture(), b"original complete data")
        self.reader.check(deadline())
        row = self.reader.operations[-1]
        self.assertTrue(row["complete"])
        self.assertLessEqual(row["start_ns"], row["end_ns"])

    def test_same_bytes_new_inode_is_sticky_refusal(self):
        self.capture()
        alternative = self.root / "replacement"
        alternative.write_bytes(self.path.read_bytes())
        os.chmod(alternative, 0o400)
        os.replace(alternative, self.path)
        with self.assertRaises(profile.ProfileError):
            self.reader.check(deadline())
        self.assertTrue(self.reader.failed)
        with self.assertRaises(profile.ProfileError):
            self.reader.check(deadline())

    def test_growth_is_not_settled_eof_and_restoring_bytes_does_not_reset(self):
        original = self.capture()
        os.chmod(self.path, 0o600)
        self.path.write_bytes(original + b"in-flight")
        os.chmod(self.path, 0o400)
        with self.assertRaises(profile.ProfileError):
            self.reader.check(deadline())
        os.chmod(self.path, 0o600)
        self.path.write_bytes(original)
        os.chmod(self.path, 0o400)
        with self.assertRaises(profile.ProfileError):
            self.reader.check(deadline())

    def test_symbolic_link_is_not_original_file(self):
        link = self.root / "link"
        link.symlink_to(self.path)
        with self.assertRaises(OSError):
            self.reader.capture(link, 1024, deadline())

    def test_symbolic_parent_directory_is_not_authorized(self):
        actual = self.root / "actual"
        actual.mkdir()
        (actual / "file").write_bytes(b"abc")
        link = self.root / "directory-link"
        link.symlink_to(actual, target_is_directory=True)
        with self.assertRaises(OSError):
            self.reader.capture(link / "file", 1024, deadline())

    def test_missing_bytes_mode_and_oversize_refused(self):
        with self.assertRaises(profile.ProfileError):
            self.reader.capture(self.path, 2, deadline())
        with self.assertRaises(profile.ProfileError):
            self.reader.capture(self.path, 1024, deadline(), mode=0o500)
        with self.assertRaises(profile.ProfileError):
            self.reader.capture(self.path, 1024, deadline(), expected=profile.pin(b"different"))

    def test_expired_window_cannot_be_renewed_by_the_capability(self):
        self.capture()
        with self.assertRaises(profile.ProfileError):
            self.reader.check(time.monotonic_ns() - 1)
        self.assertTrue(self.reader.failed)

    def test_close_prevents_further_reread(self):
        self.capture()
        self.reader.close()
        with self.assertRaises(profile.ProfileError):
            self.reader.check(deadline())


if __name__ == "__main__":
    unittest.main()
