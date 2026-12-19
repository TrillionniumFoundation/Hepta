"""Reproduce the original v95 Store with its actual historical source closure.

Run this external driver with -I -S -B. It does not overlay the historical
checkout with current modules. The complete original cold replay, builders,
byte pins and three original native transaction methods remain authoritative.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib
import json
from pathlib import Path
import resource
import sys
import time
import traceback
import unittest

HISTORICAL_COMMIT = "27549d17f7603646caacb91298291e1c3ff8c7e7"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
CONTRACT_SHA256 = "74c0b8cf9345cdb14267830ddfc4f3d4abb388b2817505d554c9c9cb29e9e503"
PROFILE = "selfhost-core-linux-x86_64-v95-bounded-recursion"
PLAN = "examples/hia_bootstrap/agent_store/build-plan.json"
PLAN_SHA256 = "1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d"
ROOT_SHA256 = "133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e"
TEST_SOURCE = "tests/test_hia_agent_store_runtime.py"
TEST_SHA256 = "2735e0e47d8da777655db5b152bead3e2e4271b181abf1fb7cfc581aa693282c"
DIRECT_TESTS = (
    "test_initializer_refuses_existing_names_without_creating_a_stage",
    "test_direct_native_cli", "test_direct_migration_batch",
)


def digest(raw):
    return sha256(raw).hexdigest()


def checked_file(path, expected=None, *, limit=4 << 20, allow_empty=False):
    path = Path(path)
    minimum = 0 if allow_empty else 1
    if path.is_symlink() or not path.is_file() or not minimum <= path.stat().st_size <= limit:
        raise ValueError("historical input is not an ordinary bounded file: " + str(path))
    raw = path.read_bytes()
    if expected is not None and digest(raw) != expected:
        raise ValueError("historical source bytes differ: " + str(path))
    return raw


def original_sources(root):
    contract_raw = checked_file(root / CONTRACT, CONTRACT_SHA256)
    contract = json.loads(contract_raw)
    sources = contract["source_identity"]["files"]
    if (contract.get("profile") != PROFILE or len(sources) != 2925
            or sources.get(TEST_SOURCE) != TEST_SHA256 or sources.get(PLAN) != PLAN_SHA256
            or contract["limits"]["internal_frame_overhead_bytes"] != 640
            or contract["limits"]["private_call_budget_rbp_offset"] != -16):
        raise ValueError("historical v95 profile or source inventory differs")
    for name, expected in sources.items():
        candidate = Path(name)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise ValueError("historical source path is not relative")
        checked_file(root / candidate, expected, limit=64 << 20, allow_empty=True)
    return {**sources, CONTRACT: digest(contract_raw)}


def historical_module(name, root, sources):
    module = importlib.import_module(name)
    filename = getattr(module, "__file__", None)
    if filename is None:
        raise ValueError("historical executable module has no source file: " + name)
    path = Path(filename).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError("historical build imported a module from another source closure: " + name)
    relative = path.relative_to(root).as_posix()
    if relative not in sources:
        raise ValueError("historical build imported an unregistered module: " + name)
    checked_file(path, sources[relative], limit=64 << 20, allow_empty=True)
    return module


def selected_artifacts(engine, modules, initializer, batch, cost, plan):
    selected = {"engine": engine, "initializer": initializer, "batch": batch, "cost_sequence": cost}
    selected |= {"module-" + str(i): modules / ("module-" + str(i) + ".bin") for i in range(4)}
    result = {name: digest(checked_file(path, limit=(4 << 20) if name == "cost_sequence" else (1 << 20)))
              for name, path in selected.items()}
    if result["engine"] != ROOT_SHA256 or plan["expected_root_sha256"] != ROOT_SHA256:
        raise ValueError("actual historical Store differs from the unchanged root pin")
    for row in plan["modules"]:
        if result["module-" + str(row["role"])] != row["sha256"]:
            raise ValueError("actual historical module differs from the unchanged module pin")
    for name, row in plan["units"].items():
        if "raw_sha256" in row:
            image = checked_file(engine.parent / (name + ".image.bin"), row["raw_sha256"], limit=1 << 20)
            result["raw-unit-" + name] = digest(image)
    return result


def execute_original_tests(case_type, selected, output):
    names = unittest.defaultTestLoader.getTestCaseNames(case_type)
    if len(names) != 3 or set(names) != set(DIRECT_TESTS):
        raise ValueError("historical direct Store test inventory differs")
    output.mkdir(mode=0o700)
    calls = output / "original-calls"
    calls.mkdir(mode=0o700)

    class CapturedOriginalStoreCases(case_type):
        call_index = 0

        def run_native(self, arguments, data=b"", expected=0):
            self.call_index += 1
            label = self._testMethodName + "-" + str(self.call_index)
            (calls / (label + ".input.bin")).write_bytes(data)
            record = {"arguments": [str(v) for v in arguments], "expected_returncode": expected,
                      "input_sha256": digest(data), "original_runner_completed": False}
            try:
                result = super().run_native(arguments, data, expected)
            except BaseException:
                record["error"] = traceback.format_exc()
                raise
            else:
                (calls / (label + ".stdout.bin")).write_bytes(result)
                record.update(original_runner_completed=True, output_sha256=digest(result),
                              original_returncode_and_empty_stderr_checked=True)
                return result
            finally:
                (calls / (label + ".json")).write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")

    for name, path in zip(("executable", "module_root", "initializer", "batch", "cost_sequence"), selected, strict=True):
        setattr(CapturedOriginalStoreCases, name, Path(path).resolve(strict=True))
    CapturedOriginalStoreCases.test_root = output
    for name in DIRECT_TESTS:
        if getattr(CapturedOriginalStoreCases, name) is not getattr(case_type, name):
            raise ValueError("historical transaction method body was replaced")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CapturedOriginalStoreCases)
    if suite.countTestCases() != 3:
        raise ValueError("historical Store runtime suite is incomplete")
    with (output / "native-controls.log").open("x") as stream:
        return unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)


def qualify(historical_root, output):
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise ValueError("historical Store driver requires the original -I -S -B import isolation")
    if any(name.split(".", 1)[0] in {"tools", "hepta", "tests"} for name in sys.modules):
        raise ValueError("historical Store driver already contains another project source closure")
    root = Path(historical_root).resolve(strict=True)
    output = Path(output)
    if output.is_symlink() or output.exists() or output.resolve().is_relative_to(root):
        raise ValueError("historical qualification needs a new output outside the source root")
    own_source = Path(__file__).read_bytes()
    sources = original_sources(root)
    sys.path.insert(0, str(root))
    original_contract = historical_module("tools.hia_selfhost_contract", root, sources)
    validated = original_contract.validate_contract()
    if validated["source_identity"]["files"] != {k: v for k, v in sources.items() if k != CONTRACT}:
        raise ValueError("historical full contract admission differs")
    output.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.native-store-historical-v95-reproduction.v1", "status": "RUNNING",
        "phase": "original-cold-replay", "historical_commit": HISTORICAL_COMMIT,
        "historical_contract_sha256": CONTRACT_SHA256, "source_manifest": sources,
        "driver_sha256": digest(own_source), "required_test_names": list(DIRECT_TESTS),
        "tests_expected": 3, "current_abi_qualified": False,
        "historical_v95_reproduced": False, "release_promoted": False,
    }
    result_path = output / "qualification.json"
    started = time.monotonic()

    def save():
        report["observed_wall_seconds"] = time.monotonic() - started
        own, children = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
        report["observed_cpu_seconds"] = own.ru_utime + own.ru_stime + children.ru_utime + children.ru_stime
        result_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    save()
    try:
        cold_module = historical_module("tools.replay_hia_selfhost_cold", root, sources)
        cold_path = output / "historical-cold.json"
        cold = cold_module.cold_replay(cold_path)
        if cold.get("status") != "COLD_SELFHOST_REPLAY_PASS" or cold.get("profile") != PROFILE:
            raise ValueError("the complete original historical cold replay did not pass")
        compiler = cold_path.with_suffix(".cold") / "qualification.evidence/B3.image.bin"
        compiler_bytes, cold_bytes = checked_file(compiler, limit=1 << 20), checked_file(cold_path, limit=4 << 20)
        admission = historical_module("tools.build_hia_json_preflight", root, sources)
        if admission.admit_cold_build(compiler_bytes, cold_bytes) != sources:
            raise ValueError("historical compiler did not admit the complete original closure")
        report.update(phase="original-store-build", compiler_sha256=digest(compiler_bytes),
                      cold_report_sha256=digest(cold_bytes))
        save()
        engine_builder = historical_module("tools.build_hia_agent_store", root, sources)
        engine = engine_builder.build(output / "engine", compiler, cold_path)
        companion = historical_module("tools.build_hia_agent_batch_commit", root, sources)
        report["phase"] = "original-initializer"
        save()
        initializer = companion.build(output / "initialize", compiler, cold_path, kind="initialize")
        report["phase"] = "original-batch"
        save()
        batch = companion.build(output / "batch", compiler, cold_path, kind="batch")
        components = historical_module("tools.build_hia_sqlite_components", root, sources)
        report["phase"] = "original-cost-sequence"
        save()
        cost_report, cost_sources = components.build_executables(
            output / "cost-sequence", compiler, cold_path,
            ("sqlite-agent-cost-sequence",), (components.START, components.INPUT), ())
        if cost_sources != sources or set(cost_report["executable_manifest"]) != {"sqlite-agent-cost-sequence"}:
            raise ValueError("historical cost companion source or product inventory differs")
        (output / "cost-sequence/build.json").write_text(json.dumps(cost_report, sort_keys=True, indent=2) + "\n")
        cost = output / "cost-sequence/hia-sqlite-agent-cost-sequence"
        plan = json.loads(checked_file(root / PLAN, PLAN_SHA256))
        selected = (engine, output / "engine/module-root", initializer, batch, cost)
        before = selected_artifacts(*selected, plan)
        report.update(phase="unchanged-original-runtime-controls", artifacts=before)
        save()
        tests = historical_module("tests.test_hia_agent_store_runtime", root, sources)
        result = execute_original_tests(tests.NativeStoreArgv, selected, output / "runtime")
        report.update(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                      skipped=len(result.skipped), expected_failures=len(result.expectedFailures),
                      unexpected_successes=len(result.unexpectedSuccesses))
        if (result.testsRun != 3 or not result.wasSuccessful() or result.failures or result.errors
                or result.skipped or result.expectedFailures or result.unexpectedSuccesses):
            raise ValueError("all three historical Store runtime methods must completely pass")
        if (selected_artifacts(*selected, plan) != before or original_sources(root) != sources
                or compiler.read_bytes() != compiler_bytes or cold_path.read_bytes() != cold_bytes
                or Path(__file__).read_bytes() != own_source
                or admission.admit_cold_build(compiler_bytes, cold_bytes) != sources):
            raise ValueError("historical source or compiled artifacts changed during qualification")
        for name in tuple(sys.modules):
            if name.split(".", 1)[0] in {"tools", "hepta", "tests"}:
                module = sys.modules[name]
                if getattr(module, "__file__", None) is not None:
                    historical_module(name, root, sources)
        report.update(status="HISTORICAL_V95_NATIVE_STORE_REPRODUCED", phase="completed",
                      historical_v95_reproduced=True)
    except BaseException:
        report.update(status="FAIL", error=traceback.format_exc())
        save()
        raise
    save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.historical_root, args.output.resolve())
    print(json.dumps({"status": report["status"], "tests_run": report["tests_run"],
                      "historical_v95_reproduced": report["historical_v95_reproduced"],
                      "qualification": str(args.output.resolve() / "qualification.json")}, sort_keys=True))


if __name__ == "__main__":
    main()
