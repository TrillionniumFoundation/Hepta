"""Actual prepared-byte controls for the native A64 finite consumer.

These controls require a completed producer artifact. They execute no Core
emitter or target. Every tamper also recomputes the outer manifest pin so the
test reaches the specific source/command relation under examination.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import time
import unittest

from tools.hia_aarch64_native_finite_inputs import (
    canonical, current_sources, original_scenarios, payload_pin, strict_json,
    validate_prepared,
)

PREPARED = OUTPUT = PIN = SOURCES = SPECS = None


class ActualPreparedReaderControls(unittest.TestCase):
    def clone(self):
        target = OUTPUT / self.id().rsplit(".", 1)[-1]
        shutil.copytree(PREPARED, target, symlinks=False)
        value = strict_json((target / "MANIFEST.json").read_bytes())
        return target, value

    def put(self, target, manifest, name, raw):
        (target / name).write_bytes(raw)
        manifest["payloads"][name] = payload_pin(raw)

    def refused(self, target, manifest):
        raw = canonical(manifest)
        (target / "MANIFEST.json").write_bytes(raw)
        with self.assertRaises((ValueError, OSError)):
            validate_prepared(target, raw, sha256(raw).hexdigest(), SOURCES, SPECS)

    def command(self, target, manifest, mutate):
        prefix = "commands/0000-native-" + SPECS[0]["name"] + "/"
        intent = strict_json((target / prefix / "INTENT.json").read_bytes())
        result = strict_json((target / prefix / "RESULT.json").read_bytes())
        mutate(intent)
        result.update(copy.deepcopy(intent))
        self.put(target, manifest, prefix + "INTENT.json", canonical(intent))
        self.put(target, manifest, prefix + "RESULT.json", canonical(result))

    def receipt(self, target, manifest, mutate):
        name = SPECS[0]["name"]
        receipt_name = name + "/native-build.json"
        receipt = strict_json((target / receipt_name).read_bytes())
        mutate(receipt)
        raw = canonical(receipt)
        self.put(target, manifest, receipt_name, raw)
        prefix = "commands/0000-native-" + name + "/"
        stdout = raw + b"\n"
        result = strict_json((target / prefix / "RESULT.json").read_bytes())
        result.update(stdout_bytes=len(stdout), stdout_sha256=sha256(stdout).hexdigest())
        self.put(target, manifest, prefix + "stdout", stdout)
        self.put(target, manifest, prefix + "RESULT.json", canonical(result))

    def test_actual_complete_producer_is_admitted(self):
        raw = (PREPARED / "MANIFEST.json").read_bytes()
        value, payloads, _ = validate_prepared(PREPARED, raw, PIN, SOURCES, SPECS)
        self.assertEqual(value["denominators"], {"scenarios": 34, "positive_calls": 354,
                                             "trap_processes": 25, "negative_controls": 2})
        self.assertEqual(sum(name.endswith("/core.o") for name in payloads), 34)

    def test_outer_explicit_pin_must_match(self):
        with self.assertRaises(ValueError):
            validate_prepared(PREPARED, (PREPARED / "MANIFEST.json").read_bytes(), "0" * 64, SOURCES, SPECS)

    def test_changed_cwd_refused_after_repin(self):
        target, manifest = self.clone()
        self.command(target, manifest, lambda intent: intent.__setitem__("cwd", "/different-source"))
        self.refused(target, manifest)

    def test_changed_source_argument_refused_after_repin(self):
        target, manifest = self.clone()
        self.command(target, manifest, lambda intent: intent["argv"].__setitem__(6, "/different-source"))
        self.refused(target, manifest)

    def test_changed_projected_input_parent_refused_after_repin(self):
        target, manifest = self.clone()
        self.command(target, manifest, lambda intent: intent["argv"].__setitem__(7, "/different/projected-core.json"))
        self.refused(target, manifest)

    def test_changed_output_argument_refused_after_repin(self):
        target, manifest = self.clone()
        self.command(target, manifest, lambda intent: intent["argv"].__setitem__(10, "/different/core.o"))
        self.refused(target, manifest)

    def test_changed_receipt_output_refused_with_consistent_raw_command(self):
        target, manifest = self.clone()
        self.receipt(target, manifest, lambda receipt: receipt.__setitem__("output", "/different/core.o"))
        self.refused(target, manifest)

    def test_changed_manifest_input_path_refused_after_repin(self):
        target, manifest = self.clone()
        self.command(target, manifest, lambda intent: intent["argv"].__setitem__(8, "/different/compiler-manifest.json"))
        self.refused(target, manifest)

    def test_relative_source_root_refused_even_when_cwd_matches(self):
        target, manifest = self.clone()
        def mutate(intent):
            intent["cwd"] = "relative-source"
            intent["argv"][6] = "relative-source"
        self.command(target, manifest, mutate)
        self.refused(target, manifest)

    def test_parent_alias_input_path_refused_after_repin(self):
        target, manifest = self.clone()
        def mutate(intent):
            old = Path(intent["argv"][7])
            intent["argv"][7] = str(old.parent / "alias" / ".." / old.name)
        self.command(target, manifest, mutate)
        self.refused(target, manifest)

    def test_changed_caller_bytes_refused_even_when_rehashed(self):
        target, manifest = self.clone()
        name = SPECS[0]["name"] + "/runtime.c"
        self.put(target, manifest, name, (target / name).read_bytes() + b"\n")
        self.refused(target, manifest)

    def test_changed_object_refused_even_when_rehashed(self):
        target, manifest = self.clone()
        name = SPECS[0]["name"] + "/core.o"
        raw = bytearray((target / name).read_bytes())
        raw[-1] ^= 1
        self.put(target, manifest, name, bytes(raw))
        self.refused(target, manifest)

    def test_host_emitter_claim_refused_with_consistent_raw_receipt(self):
        target, manifest = self.clone()
        self.receipt(target, manifest, lambda receipt: receipt["claims"].__setitem__("python_emitter_used", True))
        self.refused(target, manifest)

    def test_altered_isolated_child_code_refused_after_repin(self):
        target, manifest = self.clone()
        self.command(target, manifest, lambda intent: intent["argv"].__setitem__(5, intent["argv"][5] + "\n# changed\n"))
        self.refused(target, manifest)

    def test_boolean_count_cannot_equal_an_integer(self):
        target, manifest = self.clone()
        manifest["denominators"]["scenarios"] = True
        self.refused(target, manifest)

    def test_original_abort_status_cannot_replace_new_brk_profile(self):
        target, manifest = self.clone()
        manifest["trap_profile"]["linux_direct_returncode"] = 134
        self.refused(target, manifest)


def main():
    global PREPARED, OUTPUT, PIN, SOURCES, SPECS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    PREPARED, OUTPUT, PIN = args.prepared.resolve(), args.output.resolve(), args.manifest_sha256
    OUTPUT.mkdir(mode=0o700)
    started = time.monotonic_ns()
    SOURCES, SPECS = current_sources(), original_scenarios()
    original_raw = (PREPARED / "MANIFEST.json").read_bytes()
    value, _, physical = validate_prepared(PREPARED, original_raw, PIN, SOURCES, SPECS)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ActualPreparedReaderControls)
    if suite.countTestCases() != 16:
        raise ValueError("reader control denominator changed")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if current_sources() != SOURCES or (PREPARED / "MANIFEST.json").read_bytes() != original_raw:
        raise ValueError("reader control source or original prepared manifest changed")
    from tools.qualify_hia_aarch64_direct_linux import read_file
    if any(read_file(PREPARED / name, 64 << 20)[1] != pin for name, pin in physical.items()):
        raise ValueError("reader controls changed original producer inputs")
    report = {"schema": "hia.a64.native-finite-reader-controls.v2", "passed": result.wasSuccessful(),
              "tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
              "skipped": len(result.skipped), "elapsed_ns": time.monotonic_ns() - started,
              "prepared_manifest_sha256": PIN, "source_inputs_sha256": value["source_inputs_sha256"],
              "actual_target_execution": False, "original_payloads_unchanged": True}
    (OUTPUT / "REPORT.json").write_bytes(canonical(report))
    print(json.dumps(report))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
