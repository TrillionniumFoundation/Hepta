"""Run exact original methods or actual in-place native ABI refusal controls."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest


class ObservedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started = []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)


def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--dependency", type=Path, required=True)
    parser.add_argument("--phase", choices=("original", "counterexample", "candidate"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    assert platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
    source = args.source.absolute()
    assert source.resolve(strict=True) == source
    manifest_raw = args.manifest.read_bytes()
    manifest = json.loads(manifest_raw)
    selected = manifest["original_methods"] if args.phase == "original" else manifest["new_methods"]
    if args.phase == "candidate":
        selected = manifest["original_methods"] + manifest["new_methods"]
    selected = sorted(selected)
    assert len(selected) == {"original": 20, "counterexample": 5, "candidate": 25}[args.phase]
    os.chdir(source)
    sys.path.insert(0, str(source))
    dependency = args.dependency.resolve(strict=True)
    sys.path.insert(1, str(dependency))
    import z3
    assert dependency in Path(z3.__file__).resolve(strict=True).parents
    assert z3.get_version_string() == "4.15.4"
    suite = unittest.defaultTestLoader.loadTestsFromNames(selected)
    assert not unittest.defaultTestLoader.errors and suite.countTestCases() == len(selected)
    started = time.monotonic()
    result = unittest.TextTestRunner(verbosity=2, resultclass=ObservedResult).run(suite)
    elapsed = time.monotonic() - started
    failures = [{"method": getattr(test, "test_case", test).id(), "case": test.id(), "traceback": reason}
                for test, reason in result.failures]
    errors = [{"method": getattr(test, "test_case", test).id(), "case": test.id(), "traceback": reason}
              for test, reason in result.errors]
    same_domain = (result.started == selected and result.testsRun == len(selected)
                   and not result.skipped and not result.expectedFailures
                   and not result.unexpectedSuccesses)
    if args.phase == "counterexample":
        expected_failure = (same_domain and not errors and failures
                            and {row["method"] for row in failures} == set(selected)
                            and all("AssertionError:" in row["traceback"] and "not raised" in row["traceback"]
                                    for row in failures))
        passed = bool(expected_failure)
        classification = "BASELINE_ABI_DECLARATION_GAP_REPRODUCED" if passed else "HOLD"
    else:
        passed = same_domain and result.wasSuccessful()
        classification = "ALL_SELECTED_METHODS_PASS" if passed else "HOLD"
    record = {"schema": "hepta.host-checker-abi-methods.v1", "phase": args.phase,
              "classification": classification, "experiment_expectation_met": passed,
              "unittest_was_successful": result.wasSuccessful(), "tests_run": result.testsRun,
              "selected_methods": selected, "started_methods": result.started,
              "failures": failures, "errors": errors, "skipped": result.skipped,
              "expected_failures": [(test.id(), reason) for test, reason in result.expectedFailures],
              "unexpected_successes": [test.id() for test in result.unexpectedSuccesses],
              "elapsed_seconds": elapsed, "python": sys.executable, "prefix": sys.prefix,
              "python_version": sys.version, "platform": platform.platform(),
              "solver_version": z3.get_version_string(), "solver_module": str(Path(z3.__file__).resolve()),
              "manifest": {"bytes": len(manifest_raw), "sha256": sha256(manifest_raw).hexdigest()},
              "changed_ABI_invoked": False,
              "native_semantic_refinement_claimed": False,
              "whole_trusted_kernel_qualified": False}
    raw = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
    with args.output.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    print(json.dumps({"phase": args.phase, "classification": classification,
                      "tests": result.testsRun, "failures": len(failures), "errors": len(errors),
                      "elapsed_seconds": elapsed}, sort_keys=True), flush=True)
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
