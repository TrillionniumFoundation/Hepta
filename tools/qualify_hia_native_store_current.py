"""Run the unchanged three Store transaction controls on the current native ABI.

This qualification is separate from the original v95 byte-reproduction gate.
Both lanes keep their own result. A current-ABI pass does not turn an old ABI
pin mismatch into a historical pass or activate a default backend.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_native_store_current import (
    PROFILE, digest, require_current_sources, build as build_store,
)
from tools.hia_native_store_contract import (
    DIRECT_TESTS, EXPECTED_ROOT_SHA256, HISTORICAL_COMMIT, PLAN_SHA256,
    original_plan, validate_original_sources,
)
from tools.run_hia_unittest_gate import complete_result


def ordinary_file(path, label, limit):
    path = Path(path)
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= limit or path.stat().st_nlink != 1):
        raise ValueError("complete current Store qualification requires " + label)
    return path.read_bytes()


def artifacts(executable, module_root, initializer, batch, cost_sequence, *, compiler_sha, cold_sha):
    executable, module_root = Path(executable), Path(module_root)
    selected = {
        "engine": executable, "initializer": Path(initializer),
        "batch": Path(batch), "cost_sequence": Path(cost_sequence),
        **{"module-" + str(role): module_root / ("module-" + str(role) + ".bin")
           for role in range(4)},
    }
    identities = {}
    for name, path in selected.items():
        raw = ordinary_file(path, name, (4 << 20) if name == "cost_sequence" else (1 << 20))
        identities[name] = digest(raw)
    plan_raw = ordinary_file(executable.parent / "current-build-plan.json", "current plan", 1 << 20)
    build_raw = ordinary_file(executable.parent / "build.json", "current build", 4 << 20)
    plan, build = json.loads(plan_raw), json.loads(build_raw)
    if (plan.get("schema") != PROFILE or build.get("schema") != PROFILE
            or plan.get("image_kind") != "native-compiler-flat-unfiltered.v1"
            or build.get("status") != "CURRENT_NATIVE_STORE_BUILT_REQUIRES_RUNTIME"
            or plan.get("historical_commit") != HISTORICAL_COMMIT
            or plan.get("historical_plan_sha256") != PLAN_SHA256
            or build.get("plan_sha256") != digest(plan_raw)
            or plan.get("compiler_sha256") != compiler_sha
            or build.get("compiler_sha256") != compiler_sha
            or plan.get("cold_report_sha256") != cold_sha
            or build.get("cold_report_sha256") != cold_sha
            or build.get("executable_path") != executable.name
            or build.get("module_root") != "module-root"
            or module_root.resolve() != (executable.parent / "module-root").resolve()
            or plan.get("executable_sha256") != identities["engine"]
            or build.get("executable_sha256") != identities["engine"]
            or plan.get("executable_bytes") != executable.stat().st_size
            or build.get("all_original_application_source_bytes_retained") is not True
            or build.get("all_module_bytes_independently_checked") is not True
            or build.get("historical_v95_reproduced") is not False):
        raise ValueError("current Store build identity differs from its native source binding")
    original = original_plan()
    wanted_units = {name: row for name, row in original["units"].items() if "id" in row}
    if set(plan.get("units", {})) != set(wanted_units) or len(plan.get("modules", ())) != 4:
        raise ValueError("current Store has an incomplete original unit inventory")
    for name, row in wanted_units.items():
        current = plan["units"][name]
        image = ordinary_file(executable.parent / (name + ".image.bin"), name, 1 << 20)
        if (current.get("id") != row["id"] or current.get("source") != row["source"]
                or current.get("image_bytes") != len(image) or current.get("image_sha256") != digest(image)):
            raise ValueError("current Store native unit changed: " + name)
        identities["unit-" + name] = digest(image)
    for old, group in zip(original["modules"], plan["modules"], strict=True):
        role = old["role"]
        if (any(group.get(key) != old[key] for key in ("role", "units", "workspace", "output"))
                or group.get("sha256") != identities["module-" + str(role)]
                or group.get("bytes") != (module_root / ("module-" + str(role) + ".bin")).stat().st_size):
            raise ValueError("current Store module membership or original capacity changed")
    required = set(wanted_units) | {"bundle-packer", "current-packer", "hia-agent-store-current"}
    required |= {"module-" + str(role) for role in range(4)}
    if set(build.get("compile_receipts", {})) != required:
        raise ValueError("current Store is missing original native compilation receipts")
    for name, field in (("modules.bin", "module_manifest_sha256"),
                        ("hia_agent_store_syscalls.S", "generated_adapter_sha256"),
                        ("packer.hepta", "generated_packer_sha256")):
        raw = ordinary_file(executable.parent / name, name, 1 << 20)
        if digest(raw) != plan.get(field):
            raise ValueError("current Store generated input changed: " + name)
        identities[name] = digest(raw)
    identities.update(current_plan=digest(plan_raw), current_build=digest(build_raw))
    return identities


def runtime_suite(executable, module_root, initializer, batch, cost_sequence, output,
                  *, compiler_sha, cold_sha):
    from tests.test_hia_agent_store_runtime import NativeStoreArgv

    artifacts(executable, module_root, initializer, batch, cost_sequence,
              compiler_sha=compiler_sha, cold_sha=cold_sha)
    names = unittest.defaultTestLoader.getTestCaseNames(NativeStoreArgv)
    if set(names) != set(DIRECT_TESTS) or len(names) != 3:
        raise ValueError("original direct native Store test inventory differs")
    output = Path(output)
    output.mkdir(mode=0o700)
    captures = output / "original-calls"
    captures.mkdir(mode=0o700)

    class CurrentAbiOriginalStoreCases(NativeStoreArgv):
        call_index = 0

        def run_native(self, arguments, data=b"", expected=0):
            self.call_index += 1
            label = self._testMethodName + "-" + str(self.call_index)
            (captures / (label + ".input.bin")).write_bytes(data)
            metadata = {"arguments": [str(value) for value in arguments],
                        "expected_returncode": expected, "input_sha256": digest(data),
                        "original_runner_completed": False}
            try:
                result = super().run_native(arguments, data, expected)
            except BaseException:
                metadata["error"] = traceback.format_exc()
                raise
            else:
                (captures / (label + ".stdout.bin")).write_bytes(result)
                metadata.update(original_runner_completed=True, output_sha256=digest(result),
                                original_returncode_and_empty_stderr_checked=True)
                return result
            finally:
                (captures / (label + ".json")).write_text(
                    json.dumps(metadata, sort_keys=True, indent=2) + "\n")

    for name, value in {
        "executable": executable, "module_root": module_root, "initializer": initializer,
        "batch": batch, "cost_sequence": cost_sequence, "test_root": output,
    }.items():
        setattr(CurrentAbiOriginalStoreCases, name, Path(value).resolve(strict=True))
    return unittest.defaultTestLoader.loadTestsFromTestCase(CurrentAbiOriginalStoreCases)


def qualify(output, compiler, cold_report):
    from tools.build_hia_agent_batch_commit import build as build_companion
    from tools.build_hia_agent_store_cost_sequence import build as build_cost

    output, compiler, cold_report = map(Path, (output, compiler, cold_report))
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    require_current_sources(admitted)
    validate_original_sources()
    output.mkdir(mode=0o700)
    identity = {"compiler_sha": digest(compiler_bytes), "cold_sha": digest(cold_bytes)}
    report = {
        "schema": PROFILE, "status": "RUNNING", "phase": "current-abi-store",
        "compiler_sha256": identity["compiler_sha"], "cold_report_sha256": identity["cold_sha"],
        "source_manifest": admitted, "required_test_names": list(DIRECT_TESTS), "tests_expected": 3,
        "required_companions": ["initializer", "batch", "cost_sequence"],
        "historical_baseline": {"commit": HISTORICAL_COMMIT, "plan_sha256": PLAN_SHA256,
                                "root_sha256": EXPECTED_ROOT_SHA256,
                                "original_source_identity_checked": True,
                                "historical_byte_reproduction_performed": False},
        "historical_v95_reproduced": False, "native_store_engine_qualified": False,
        "public_agent_backend_qualified": False, "default_sqlite_replaced": False,
        "current_v4_artifact_replaced": False, "release_promoted": False,
    }
    path = output / "qualification.json"

    def save():
        path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    save()
    try:
        engine = build_store(output / "engine", compiler, cold_report)
        module_root = output / "engine" / "module-root"
        report["phase"] = "initializer"
        save()
        initializer = build_companion(output / "initialize", compiler, cold_report, kind="initialize")
        report["phase"] = "batch"
        save()
        batch = build_companion(output / "batch", compiler, cold_report, kind="batch")
        report["phase"] = "cost-sequence"
        save()
        cost = build_cost(output / "cost-sequence", compiler, cold_report)
        selected = (engine, module_root, initializer, batch, cost)
        before = artifacts(*selected, **identity)
        report.update(phase="unchanged-original-runtime-controls", artifacts=before)
        save()
        suite = runtime_suite(*selected, output / "runtime", **identity)
        if suite.countTestCases() != 3:
            raise ValueError("current Store original runtime suite is incomplete")
        with (output / "native-controls.log").open("x") as stream:
            result = unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)
        report.update(tests_run=result.testsRun, failures=len(result.failures),
                      errors=len(result.errors), skipped=len(result.skipped),
                      expected_failures=len(result.expectedFailures),
                      unexpected_successes=len(result.unexpectedSuccesses))
        if not complete_result(result, 3):
            raise ValueError("original native Store transaction controls did not completely pass")
        if (artifacts(*selected, **identity) != before or compiler.read_bytes() != compiler_bytes
                or cold_report.read_bytes() != cold_bytes or current_sources() != admitted
                or admit_cold_build(compiler_bytes, cold_bytes) != admitted):
            raise ValueError("current Store qualification inputs changed")
        validate_original_sources()
        report.update(status="NATIVE_STORE_CURRENT_ABI_DIRECT_PASS", phase="completed",
                      native_store_engine_qualified=True)
    except BaseException:
        report.update(status="FAIL", error=traceback.format_exc())
        save()
        raise
    save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve())
    print(json.dumps({"status": result["status"], "tests_run": result["tests_run"],
                      "historical_v95_reproduced": False,
                      "qualification": str(args.output.resolve() / "qualification.json")}, sort_keys=True))


if __name__ == "__main__":
    main()
