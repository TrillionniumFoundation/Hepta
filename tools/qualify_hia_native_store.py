"""Build and run the complete original direct native Store controls.

All four modules and required initializer/batch/cost-sequence companions are
built from a matching current-source cold compiler. Historical Store pins and
all original test bodies remain unchanged. No default Store is activated.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_native_store_contract import (
    DIRECT_TESTS, EXPECTED_ROOT_SHA256, HISTORICAL_COMMIT, original_plan,
    require_registered_sources, validate_original_sources,
)
from tools.run_hia_unittest_gate import complete_result


def digest(raw):
    return sha256(raw).hexdigest()


def artifacts(executable, module_root, initializer, batch, cost_sequence):
    selected = {
        "engine": Path(executable), "initializer": Path(initializer),
        "batch": Path(batch), "cost_sequence": Path(cost_sequence),
        **{"module-" + str(role): Path(module_root) / ("module-" + str(role) + ".bin")
           for role in range(4)},
    }
    identities = {}
    for name, path in selected.items():
        limit = (4 << 20) if name == "cost_sequence" else (1 << 20)
        if (path.is_symlink() or not path.is_file()
                or not 0 < path.stat().st_size <= limit or path.stat().st_nlink != 1):
            raise ValueError("complete native Store qualification requires " + name)
        identities[name] = digest(path.read_bytes())
    plan = original_plan()
    if identities["engine"] != EXPECTED_ROOT_SHA256:
        raise ValueError("native Store engine differs from the unchanged v95 pin")
    for group in plan["modules"]:
        if identities["module-" + str(group["role"])] != group["sha256"]:
            raise ValueError("native Store module differs from its unchanged v95 pin")
    return identities


def runtime_suite(executable, module_root, initializer, batch, cost_sequence, output):
    from tests.test_hia_agent_store_runtime import NativeStoreArgv

    artifacts(executable, module_root, initializer, batch, cost_sequence)
    names = unittest.defaultTestLoader.getTestCaseNames(NativeStoreArgv)
    if set(names) != set(DIRECT_TESTS) or len(names) != 3:
        raise ValueError("original direct native Store test inventory differs")
    output = Path(output)
    output.mkdir(mode=0o700)
    captures = output / "original-calls"
    captures.mkdir(mode=0o700)

    class RetainedNativeStoreCases(NativeStoreArgv):
        # Original tests and subprocess implementations are unchanged. This
        # wrapper retains their checked input/output before temporary state is
        # removed. No synthetic process response or replacement engine exists.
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
        setattr(RetainedNativeStoreCases, name, Path(value).resolve(strict=True))
    return unittest.defaultTestLoader.loadTestsFromTestCase(RetainedNativeStoreCases)


def qualify(output, compiler, cold_report, *, compiler_profile='matching-current-cold',
            transaction_source_builder_manifest=None, transaction_source_builder_manifest_sha256=None,
            cost_source_builder_manifest=None, cost_source_builder_manifest_sha256=None):
    from tools.build_hia_agent_store import build as build_store
    from tools.build_hia_agent_batch_commit import build as build_companion
    from tools.build_hia_agent_store_cost_sequence import build as build_cost

    if (transaction_source_builder_manifest is None) != (transaction_source_builder_manifest_sha256 is None):
        raise ValueError('transaction qualification needs the v3 manifest and its SHA256 together')
    if (cost_source_builder_manifest is None) != (cost_source_builder_manifest_sha256 is None):
        raise ValueError('cost qualification needs the v3 manifest and its SHA256 together')
    output, compiler, cold_report = map(Path, (output, compiler, cold_report))
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    if compiler_profile not in ('matching-current-cold', 'historical-v95-source'):
        raise ValueError('unknown explicit Store compiler profile')
    require_registered_sources(admitted)
    validate_original_sources()
    transaction_options = {}
    if transaction_source_builder_manifest is not None:
        from tools.hia_agent_transaction_native_build import TransactionBuild, verify_companion
        admission = TransactionBuild(compiler, cold_report, transaction_source_builder_manifest,
                                     transaction_source_builder_manifest_sha256)
        if admission.compiler != compiler_bytes or admission.cold != cold_bytes or admission.sources != admitted:
            raise ValueError('Store transaction source-builder admission changed')
        transaction_options = dict(source_builder_manifest=transaction_source_builder_manifest,
                                   source_builder_manifest_sha256=transaction_source_builder_manifest_sha256)
    cost_options = {}
    if cost_source_builder_manifest is not None:
        from tools.hia_store_cost_native_build import CostBuild, verify_cost
        cost_admission = CostBuild(compiler, cold_report, cost_source_builder_manifest,
                                   cost_source_builder_manifest_sha256)
        if (cost_admission.compiler != compiler_bytes or cost_admission.cold != cold_bytes
                or cost_admission.sources != admitted):
            raise ValueError('Store cost source-builder admission changed')
        cost_options = dict(source_builder_manifest=cost_source_builder_manifest,
                            source_builder_manifest_sha256=cost_source_builder_manifest_sha256)
    output.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.native-store-direct-qualification.v1",
        "status": "RUNNING", "phase": "store",
        "historical_commit": HISTORICAL_COMMIT,
        "compiler_sha256": digest(compiler_bytes),
        "cold_report_sha256": digest(cold_bytes), "source_manifest": admitted,
        "required_test_names": list(DIRECT_TESTS),
        "required_companions": ["initializer", "batch", "cost_sequence"],
        "tests_expected": 3,
        "native_store_engine_qualified": False,
        "public_agent_backend_qualified": False,
        "default_sqlite_replaced": False,
        "current_v4_artifact_replaced": False,
        "release_promoted": False,
    }
    path = output / "qualification.json"

    def save():
        path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    save()
    try:
        engine = build_store(output / "engine", compiler, cold_report,
                             compiler_profile=compiler_profile)
        compatibility = None
        if compiler_profile == 'historical-v95-source':
            from tools.hia_store_v95_compiler import admit as admit_compatibility
            compatibility = admit_compatibility(output / 'engine' / 'compiler-profile', compiler, cold_report)
            report.update(schema='hepta.hia.native-store-direct-qualification.v2',
                          engine_compiler_profile=compiler_profile,
                          engine_compiler_sha256=digest(compatibility.image.raw),
                          engine_compiler_build_sha256=digest(compatibility.report.raw),
                          historical_compiler_binary_used=False)
        module_root = output / "engine" / "module-root"
        report["phase"] = "initializer"
        save()
        initializer = build_companion(output / "initialize", compiler, cold_report, kind="initialize",
                                      **transaction_options)
        report["phase"] = "batch"
        save()
        batch = build_companion(output / "batch", compiler, cold_report, kind="batch", **transaction_options)
        report["phase"] = "cost-sequence"
        save()
        cost = build_cost(output / "cost-sequence", compiler, cold_report, **cost_options)
        selected = (engine, module_root, initializer, batch, cost)
        def transaction_receipts():
            admission.check()
            return {kind: verify_companion(path, kind, transaction_source_builder_manifest_sha256,
                                           compiler_bytes, cold_bytes)
                    for kind, path in (('initialize', initializer), ('batch', batch))}

        if transaction_options:
            report['native_transaction_receipts'] = transaction_receipts()
            report['transaction_source_builder_manifest_sha256'] = transaction_source_builder_manifest_sha256

        def cost_receipt():
            cost_admission.check()
            return verify_cost(cost, cost_source_builder_manifest_sha256, compiler_bytes, cold_bytes)

        if cost_options:
            report['native_cost_receipt'] = cost_receipt()
            report['cost_source_builder_manifest_sha256'] = cost_source_builder_manifest_sha256
        before = artifacts(*selected)
        report.update(phase="original-native-controls", artifacts=before)
        save()
        suite = runtime_suite(*selected, output / "runtime")
        if suite.countTestCases() != 3:
            raise ValueError("native Store suite is incomplete")
        with (output / "native-controls.log").open("x") as stream:
            result = unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)
        report.update(tests_run=result.testsRun, failures=len(result.failures),
                      errors=len(result.errors), skipped=len(result.skipped),
                      expected_failures=len(result.expectedFailures),
                      unexpected_successes=len(result.unexpectedSuccesses))
        if not complete_result(result, 3):
            raise ValueError("original native Store controls did not completely pass")
        if (artifacts(*selected) != before or compiler.read_bytes() != compiler_bytes
                or cold_report.read_bytes() != cold_bytes or current_sources() != admitted
                or admit_cold_build(compiler_bytes, cold_bytes) != admitted):
            raise ValueError("native Store qualification inputs changed")
        validate_original_sources()
        if transaction_options and report['native_transaction_receipts'] != transaction_receipts():
            raise ValueError('Store transaction receipts changed during original controls')
        if cost_options and report['native_cost_receipt'] != cost_receipt():
            raise ValueError('Store cost receipt changed during original controls')
        if compatibility is not None:
            compatibility.recheck()
        report.update(status="NATIVE_STORE_DIRECT_PASS", phase="completed",
                      native_store_engine_qualified=True)
        save()
        if compatibility is not None:
            compatibility.recheck()
    except BaseException:
        report.update(status="FAIL", native_store_engine_qualified=False,
                      error=traceback.format_exc())
        save()
        raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument('--compiler-profile', choices=('matching-current-cold', 'historical-v95-source'),
                        default='matching-current-cold')
    parser.add_argument('--transaction-source-builder-manifest', type=Path,
                        help='explicit v3 route for the initializer and batch companions only')
    parser.add_argument('--transaction-source-builder-manifest-sha256')
    parser.add_argument('--cost-source-builder-manifest', type=Path,
                        help='explicit v3 route for the cost-sequence companion only')
    parser.add_argument('--cost-source-builder-manifest-sha256')
    args = parser.parse_args()
    result = qualify(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                     compiler_profile=args.compiler_profile,
                     transaction_source_builder_manifest=args.transaction_source_builder_manifest,
                     transaction_source_builder_manifest_sha256=args.transaction_source_builder_manifest_sha256,
                     cost_source_builder_manifest=args.cost_source_builder_manifest,
                     cost_source_builder_manifest_sha256=args.cost_source_builder_manifest_sha256)
    print(json.dumps({"status": result["status"], "tests_run": result["tests_run"],
                      "qualification": str(args.output.resolve() / "qualification.json")}, sort_keys=True))


if __name__ == "__main__":
    main()
