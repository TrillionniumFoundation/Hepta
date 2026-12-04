"""Neutral data controls only: no actual package, native target or provider."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_package as original
import benchmark_hia_kernel_sse2 as runner
import hia_kernel_package_profile as package
import hia_kernel_sse2_profile as profile


def request():
    return {"schema": profile.REQUEST_SCHEMA, "request_id": "neutral-data-only",
        "package_path": "/neutral/package", "depot_path": "/neutral/depot", "output_dir": "/neutral/new-output",
        "cpu": 0, "tools": {x: {"path": "/neutral/" + x, "sha256": "1" * 64}
                              for x in ("cc", "cxx", "rustc", "objdump")},
        "environment": {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
                        "GLIBC_TUNABLES": profile.TUNABLES},
        "adapter_sha256": profile.ADAPTER_PIN["sha256"], "runner_sha256": "2" * 64,
        "profile_sha256": "3" * 64, "episode_seconds": 600,
        "expected_host": {"node": "neutral", "machine_id_sha256": "4" * 64,
                          "boot_sha256": "5" * 64, "libc_sha256": "6" * 64},
        "operator_window": {"identity": "neutral unit fixture, no actual scheduling authority",
            "scope": "operator-coordinated native timing window; no host exclusivity proof"}}


def neutral_elf():
    """Small ELF-shaped byte fixture. It is never written as an executable."""
    raw = bytearray(0x2100)
    ident = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    struct.pack_into("<16sHHIQQQI6H", raw, 0, ident, 3, 62, 1, 0, 64, 0x200, 0, 64, 56, 2, 64, 6, 0)
    struct.pack_into("<II6Q", raw, 64, 1, 5, 0x1000, 0x1000, 0x1000, 16, 16, 4096)
    struct.pack_into("<II6Q", raw, 120, 1, 6, 0x2000, 0x2000, 0x2000, 8, 8, 4096)
    names = b"\0reference_zero\0memcpy\0"
    rows = [(0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 6, 0x1000, 0x1000, 16, 0, 0, 16, 0),
            (0, 3, 2, 0x1100, 0x1100, len(names), 0, 0, 1, 0),
            (0, 11, 2, 0x1200, 0x1200, 72, 2, 1, 8, 24),
            (0, 4, 2, 0x1300, 0x1300, 24, 3, 5, 8, 24),
            (0, 1, 3, 0x2000, 0x2000, 8, 0, 0, 8, 0)]
    for index, row in enumerate(rows):
        struct.pack_into("<IIQQQQIIQQ", raw, 0x200 + index * 64, *row)
    raw[0x1000] = 0xc3
    raw[0x1100:0x1100 + len(names)] = names
    struct.pack_into("<IBBHQQ", raw, 0x1218, 1, 0x12, 0, 1, 0x1000, 1)
    struct.pack_into("<IBBHQQ", raw, 0x1230, names.index(b"memcpy"), 0x12, 0, 0, 0, 0)
    struct.pack_into("<QQq", raw, 0x1300, 0x2000, (2 << 32) | 6, 0)
    return bytes(raw)


def neutral_observation(phase="before"):
    functions = []
    for symbol, offset in (("memcpy", 0x1200), ("memmove", 0x1300)):
        functions.append({"symbol": symbol, "address": 0x700000 + offset, "base": 0x700000,
            "offset": offset, "path": "/neutral/libc.so",
            "implementations": [{"name": "__" + symbol + "_sse2_unaligned_erms", "offset": offset, "usable": True}]})
    return {"record": "sse2-identity", "schema": "hepta.hia.kernel-sse2-process.v1", "phase": phase,
        "cpu": 0, "glibc_version": "2.43", "tunables": profile.TUNABLES,
        "active_features": {"SSE2": True, **{x: False for x in profile.HIGH_FEATURES}},
        "ifunc_api": {"path": "/neutral/libc.so", "base": 0x700000, "offset": 0x1100},
        "target": {"path": "/neutral/reference.so", "base": 0x400000, "offset": 0x1000, "symbol": "reference_zero"},
        "memory_functions": functions,
        "memory_relocations": [{"symbol": "memcpy", "offset": 0x2000, "type": 6,
                                 "slot": 0x402000, "address": 0x701200}]}


MAPS = (b"00401000-00402000 r-xp 00001000 00:01 2 /neutral/reference.so\n"
        b"00701000-00702000 r-xp 00001000 00:01 3 /neutral/libc.so\n")


def stream(before=None, after=None, samples=None, maps_before=MAPS, maps_after=MAPS):
    before = deepcopy(before if before is not None else neutral_observation())
    after = deepcopy(after if after is not None else dict(before, phase="after"))
    if samples is None:
        samples = [{"batch": i, "elapsed_ns": 1000000, "calls": 100000, "ns_per_call": 10.0,
                    "checksum": 0x123456789abcdef + 100000} for i in range(21)]
    def observation(doc, maps_):
        return package.wire(doc) + b"---SSE2-PROCESS-MAPS---\n" + maps_ + b"---END-SSE2-PROCESS-MAPS---\n"
    return observation(before, maps_before) + b"".join(package.wire(x) for x in samples) + observation(after, maps_after)


class SameIsaDataControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = next(x for x in profile.inventory() if x["phase"] == "legacy-v6" and
                        x["mode"] == "zero" and x["length"] == 0 and x["arm"] == "cpp-sse2")
        cls.bindings = profile.elf_bindings(neutral_elf(), "reference_zero")

    def parse(self, raw):
        return profile.split_measurement(raw, self.case, 0, "/neutral/reference.so", "reference_zero", self.bindings)

    def reject_before(self, value):
        with self.assertRaises(original.CampaignError):
            self.parse(stream(before=value))

    def test_all_old_rows_and_unsupported_denominator_survive(self):
        report = profile.initial_report()
        self.assertEqual(report["cases"][:2489], package.initial_report()["cases"])
        self.assertEqual(len(report["cases"]), 3113)
        self.assertEqual(sum(x["status"] == "UNSUPPORTED_NATIVE_PROFILE" for x in report["cases"]), 1242)
        self.assertEqual(len({tuple(x["key"]) for x in report["cases"]}), 3113)
        self.assertIsNone(report["complete_economic_cost"])
        self.assertFalse(report["qualified"])

    def test_every_input_layout_group_has_three_rotating_arms(self):
        rows = profile.inventory()
        self.assertEqual(len(rows), 624)
        for group in range(208):
            trio = rows[3 * group:3 * group + 3]
            self.assertEqual([x["arm"] for x in trio], [profile.ARMS[(group + p) % 3] for p in range(3)])
            for field in ("original_case_key", "mode", "length", "phase", "layout", "gap", "address_order",
                          "calls_per_batch", "warmup_batches", "samples_per_case"):
                self.assertEqual(trio[0][field], trio[1][field])
                self.assertEqual(trio[0][field], trio[2][field])
            self.assertEqual((trio[0]["samples_per_case"], trio[0]["warmup_batches"]), (21, 3))

    def test_request_has_no_declarative_success_or_budget_override(self):
        good = request()
        self.assertEqual(profile.frozen_request(package.wire(good)), good)
        for field, value in (("episode_seconds", 601), ("episode_seconds", True), ("qualified", True),
                             ("adapter_sha256", "0" * 64)):
            bad = deepcopy(good); bad[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(original.CampaignError):
                profile.frozen_request(package.wire(bad))

    def test_missing_host_and_noncanonical_original_request_refused(self):
        bad = request(); del bad["expected_host"]["libc_sha256"]
        with self.assertRaises(original.CampaignError):
            profile.frozen_request(package.wire(bad))
        with self.assertRaises(original.CampaignError):
            profile.frozen_request(json.dumps(request()).encode())

    def test_loader_override_or_incomplete_mask_refused(self):
        for change in ({"LD_PRELOAD": "/neutral/override.so"},
                       {"GLIBC_TUNABLES": profile.TUNABLES.replace(",-AVX_Fast_Unaligned_Load", "")}):
            bad = request(); bad["environment"].update(change)
            with self.subTest(change=change), self.assertRaises(original.CampaignError):
                profile.frozen_request(package.wire(bad))

    def test_original_native_reference_flags_are_not_used(self):
        for arm in profile.ARMS[:2]:
            command = profile.reference_command(arm, "/neutral/compiler", "/neutral/source", "/neutral/output")
            self.assertNotIn("-march=native", command)
            self.assertNotIn("target-cpu=native", command)
            self.assertTrue("-march=x86-64" in command or "target-cpu=x86-64" in command)
        self.assertNotIn("-Prefer_ERMS", profile.TUNABLES)
        self.assertNotIn("-Prefer_FSRM", profile.TUNABLES)

    def test_serialized_package_cannot_dispatch(self):
        with self.assertRaisesRegex(original.CampaignError, "actual complete package"):
            runner._Comparison(request(), b"{}", Path("/neutral/output"), {"qualified": True},
                               None, None, b"neutral", [0], episode_start_ns=1)

    def test_no_command_budget_is_renewed_or_extended(self):
        self.assertEqual(runner.command_allowance(600_000_000_000, 0, 120), 120)
        self.assertEqual(runner.command_allowance(600_000_000_000, 0, 10), 10)
        self.assertEqual(runner.command_allowance(600_000_000_000, 530_000_000_000, 120), 7)
        with self.assertRaises(original.CampaignError):
            runner.command_allowance(600_000_000_000, 537_000_000_000, 120)
        with self.assertRaises(original.CampaignError):
            runner.command_allowance(600_000_000_000, 0, 121)

    def test_cost_union_retains_failed_and_unknown_prefixes(self):
        report = {"commands": [
            {"index": 0, "status": "FAILED", "intent": {"role": "sse2-native-build:sum"},
             "actual_outer_interval": {"start_ns": 10, "end_ns": 30}},
            {"index": 1, "status": "UNKNOWN", "intent": {"role": "sse2-measurement:2489"},
             "actual_outer_interval": {"start_ns": 25, "end_ns": 40}},
            {"index": 2, "status": "UNKNOWN", "intent": {"role": "sse2-measurement:2490"},
             "actual_outer_interval": {"start_ns": 40, "end_ns": None}}]}
        coverage = runner.known_costs(report, [{"start_ns": 5, "end_ns": 45}, {"start_ns": 10, "end_ns": 30}])
        self.assertEqual(coverage["union"]["covered_ns"], 40)
        self.assertEqual(coverage["unknown_commands_retained"], [1, 2])
        self.assertEqual(coverage["categories"]["native_compilation_including_internal_proof"]["covered_ns"], 20)
        self.assertIsNone(coverage["complete_economic_cost"])
        self.assertIsNone(coverage["model_cost_outside_no_provider_episode"])

    def test_data_projection_does_not_upgrade_to_capability(self):
        value = self.parse(stream())
        self.assertEqual(len(value["samples"]), 21)
        self.assertEqual(type(value), dict)
        self.assertNotIn("qualified", value)
        self.assertNotIn("authenticated", value)

    def test_active_higher_isa_and_boolean_substitution_refused(self):
        for feature in profile.HIGH_FEATURES:
            for value in (True, 0):
                bad = neutral_observation(); bad["active_features"][feature] = value
                with self.subTest(feature=feature, value=value):
                    self.reject_before(bad)

    def test_actual_ifunc_must_match_allowed_name_address_and_usable(self):
        bad = neutral_observation(); bad["memory_functions"][0]["implementations"][0]["name"] = "__memcpy_avx_unaligned"
        self.reject_before(bad)
        for field, value in (("offset", 0x1201), ("usable", False), ("usable", 1)):
            bad = neutral_observation(); bad["memory_functions"][0]["implementations"][0][field] = value
            self.reject_before(bad)

    def test_erms_is_not_rejected_as_a_higher_instruction_set(self):
        value = neutral_observation()
        for function in value["memory_functions"]:
            function["implementations"][0]["name"] = "__" + function["symbol"] + "_erms"
        self.assertEqual(len(self.parse(stream(before=value))["samples"]), 21)

    def test_incomplete_or_duplicated_implementation_inventory_refused(self):
        for entries in ([], [neutral_observation()["memory_functions"][0]["implementations"][0]] * 2):
            bad = neutral_observation(); bad["memory_functions"][0]["implementations"] = entries
            self.reject_before(bad)

    def test_ifunc_query_from_other_library_refused(self):
        bad = neutral_observation(); bad["ifunc_api"]["path"] = "/neutral/other-libc.so"
        self.reject_before(bad)

    def test_actual_got_slot_matches_original_elf_and_resolved_function(self):
        for field, value in (("offset", 0x2008), ("slot", 0x402008), ("address", 0x701300), ("type", 7)):
            bad = neutral_observation(); bad["memory_relocations"][0][field] = value
            self.reject_before(bad)
        bad = neutral_observation(); bad["memory_relocations"] = []
        self.reject_before(bad)

    def test_target_must_be_original_dynamic_export(self):
        for field, value in (("offset", 0x1001), ("symbol", "replacement"), ("path", "/neutral/replacement.so")):
            bad = neutral_observation(); bad["target"][field] = value
            self.reject_before(bad)

    def test_same_process_after_and_all_maps_are_required(self):
        for raw in (stream().split(package.wire(neutral_observation("after")))[0],
                    stream(maps_after=MAPS.replace(b"00:01 2", b"00:01 9")),
                    stream().replace(b"---END-SSE2-PROCESS-MAPS---\n", b"", 1)):
            with self.assertRaises((original.CampaignError, ValueError)):
                self.parse(raw)

    def test_dropped_or_changed_timing_samples_refused(self):
        samples = [{"batch": i, "elapsed_ns": 1000000, "calls": 100000, "ns_per_call": 10.0,
                    "checksum": 0x123456789abcdef + 100000} for i in range(21)]
        with self.assertRaises(original.CampaignError):
            self.parse(stream(samples=samples[:-1]))
        samples[0]["checksum"] += 1
        with self.assertRaises(original.CampaignError):
            self.parse(stream(samples=samples))

    def test_elf_join_preserves_full_relocation_domain(self):
        self.assertEqual(self.bindings["target"], {"address": 0x1000, "bytes": 1})
        self.assertEqual(self.bindings["memory_relocations"], [{"symbol": "memcpy", "offset": 0x2000, "type": 6}])
        bad = bytearray(neutral_elf()); struct.pack_into("<Q", bad, 0x1308, (2 << 32) | 1)
        with self.assertRaises(original.CampaignError):
            profile.elf_bindings(bytes(bad), "reference_zero")
        with self.assertRaises(original.CampaignError):
            profile.elf_bindings(neutral_elf()[:0x1001], "reference_zero")

    def test_executable_address_must_map_the_same_file_bytes(self):
        maps = profile._maps(MAPS)
        self.assertEqual(profile.mapped_file_offset(maps, "/neutral/reference.so", 0x400000, 0x401000,
                         self.bindings["executable_segments"]), 0x1000)
        for change in ({"offset": 0x2000}, {"permissions": "r--p"}, {"path": "/neutral/replacement.so"}):
            bad = deepcopy(maps); bad[0].update(change)
            with self.assertRaises(original.CampaignError):
                profile.mapped_file_offset(bad, "/neutral/reference.so", 0x400000, 0x401000,
                                           self.bindings["executable_segments"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
