"""Qualify both Core-loan native components after a matching full-source cold run.

This explicit post-cold entry never starts cold recursively, accepts a prototype
build receipt, drops a test family, or changes the existing 180s/3s process budget.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

MODULES = (
    "tests.test_hia_core_loan_module_object_native",
    "tests.test_hia_core_loan_module_linker_native",
)
PROTOTYPE_SELECTORS = ("HEPTA_CORE_LOAN_OBJECT_BUILD", "HEPTA_CORE_LOAN_LINKER_DEVELOPMENT")
MINIMUM_ORIGINAL_CHECKS = 5149


def _cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _cases(item)
        else:
            yield item.id()


def _run_tests(summary_path, native_options=None):
    """Fresh host test process; actual fixtures require their completed cold."""
    if any(key in os.environ for key in PROTOTYPE_SELECTORS):
        raise ValueError("Prototype selection is outside the post-cold product gate")
    suites, identities, modules = [], {}, {}
    for name in MODULES:
        module = importlib.import_module(name)
        if native_options is not None:
            module.NATIVE_BUILD_OPTIONS = dict(native_options)
        modules[name] = module
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        identities[name] = list(_cases(suite))
        if not identities[name]:
            raise ValueError("Required native component has no tests: " + name)
        suites.append(suite)
    expected = sum(len(names) for names in identities.values())
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(suites))
    modes = {name: [getattr(value, 'mode', None) for value in module.__dict__.values()
                   if isinstance(value, type) and issubclass(value, unittest.TestCase)
                   and value.__module__ == name] for name, module in modules.items()}
    matching_modes = all(values and all(mode == 'MATCHING_COMPLETE_SOURCE_COLD' for mode in values)
                         for values in modes.values())
    clean = not (result.errors or result.failures or result.skipped
                 or result.expectedFailures or result.unexpectedSuccesses)
    summary = {
        "schema": "hepta.hia.core-loan-modules-test-summary.v1",
        "status": "PASS" if (result.wasSuccessful() and result.testsRun == expected
                            and clean and matching_modes) else "FAIL",
        "discovered": expected, "tests": result.testsRun,
        "failures": len(result.failures), "errors": len(result.errors),
        "skips": len(result.skipped), "required_test_ids": identities,
        "expected_failures": len(result.expectedFailures),
        "unexpected_successes": len(result.unexpectedSuccesses), "component_modes": modes,
        "python": {"isolated": bool(sys.flags.isolated), "no_site": bool(sys.flags.no_site),
                   "dont_write_bytecode": bool(sys.flags.dont_write_bytecode)},
        "object_native_observations": modules[MODULES[0]].OBSERVATIONS,
        "linker_native_observations": modules[MODULES[1]].OBSERVATIONS,
        "linked_executions": modules[MODULES[1]].EXECUTIONS,
    }
    Path(summary_path).write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    return 0 if summary["status"] == "PASS" else 1


def qualify(output: Path, compiler: Path, cold_report: Path, *,
            source_builder_manifest=None, source_builder_manifest_sha256=None):
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.hia_selfhost_process_owner import run_owned
    from tools.qualify_hia_selfhost import checkout_identity

    if any(key in os.environ for key in PROTOTYPE_SELECTORS):
        raise ValueError("Prototype selection is outside the post-cold product gate")
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError("Core loan qualification needs the native source-builder manifest and SHA256 together")
    compiler_raw = compiler.read_bytes()
    cold_raw = cold_report.read_bytes()
    sources = admit_cold_build(compiler_raw, cold_raw)
    cold = json.loads(cold_raw)
    nested_path = Path(cold["nested_report"])
    nested_raw = nested_path.read_bytes()
    nested = json.loads(nested_raw)
    original_checks = nested.get("checks")
    if (sha256(nested_raw).hexdigest() != cold.get("nested_report_sha256")
            or nested.get("status") != "SELF_HOSTED_FIXED_CORE_PASS"
            or nested.get("source_manifest") != sources
            or type(original_checks) is not dict or len(original_checks) < MINIMUM_ORIGINAL_CHECKS
            or any(value is not True for value in original_checks.values())
            or cold.get("qualification_wall_limit_seconds") != 180
            or cold.get("cleanup_wall_limit_seconds") != 3):
        raise ValueError("Complete unchanged-budget nested cold evidence is required")
    nested_compiler = Path(nested["generations"][-1]["produced_image"])
    if nested_compiler.read_bytes() != compiler_raw:
        raise ValueError("Test fixtures and explicit compiler must select identical bytes")
    required = {
        "examples/hia_bootstrap/core_loan_module_object.hepta",
        "examples/hia_bootstrap/core_loan_module_linker.hepta",
        "tools/build_hia_core_loan_module_object.py",
        "tools/build_hia_core_loan_module_linker.py",
        "tools/qualify_hia_core_loan_modules.py",
        *(name.replace(".", "/") + ".py" for name in MODULES),
    }
    if not required <= sources.keys():
        raise ValueError("Both component sources/builders/tests must belong to the cold contract")
    options = None
    if source_builder_manifest is not None:
        from tools.hia_core_loan_module_native_build import LoanBuild, verify_fixture
        selected = Path(source_builder_manifest).absolute()
        admission = LoanBuild(compiler, cold_report, selected, source_builder_manifest_sha256)
        if admission.compiler != compiler_raw or admission.cold != cold_raw or admission.sources != sources:
            raise ValueError("Core loan source-builder admission changed")
        options = {"source_builder_manifest": str(selected),
                   "source_builder_manifest_sha256": source_builder_manifest_sha256}
    output.mkdir(mode=0o700)
    temporary = output / "tmp"
    temporary.mkdir(mode=0o700)
    summary_path = output / "test-summary.json"
    arguments = repr(str(summary_path)) + (", " + repr(options) if options is not None else "")
    child = ("import sys; sys.path.insert(0, " + repr(str(ROOT)) + "); "
             "from tools.qualify_hia_core_loan_modules import _run_tests; "
             "raise SystemExit(_run_tests(" + arguments + "))")
    command = [sys.executable, "-I", "-S", "-B", "-c", child]
    environment = {
        "PATH": "/usr/bin:/bin", "TMPDIR": str(temporary),
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
        "PYTHONDONTWRITEBYTECODE": "1",
        "HEPTA_HIA_CORE_LOAN_OBJECT_COLD_REPORT": str(cold_report),
        "HEPTA_HIA_CORE_LOAN_OBJECT_FIXTURE_EVIDENCE": str(output / "object-fixture"),
        "HEPTA_HIA_CORE_LOAN_LINKER_COLD_REPORT": str(cold_report),
        "HEPTA_HIA_CORE_LOAN_LINKER_FIXTURE_EVIDENCE": str(output / "linker-fixture"),
    }
    checkout = checkout_identity()
    owner = run_owned(command, cwd=output, env=environment,
                      stdout_path=output / "stdout.log", stderr_path=output / "stderr.log",
                      receipt_path=output / "process-owner.json",
                      qualification_seconds=180, cleanup_seconds=3)
    owner_complete = (owner.get("status") == "OWNED_PROCESS_COMPLETED"
                      and owner.get("exit_observed_before_deadline") is True
                      and owner.get("timed_out") is False
                      and owner.get("cleanup", {}).get("complete") is True)
    summary = json.loads(summary_path.read_bytes()) if owner_complete and summary_path.exists() else None
    checks = {
        "completed_matching_full_source_cold": True,
        "original_nested_checks_all_pass": True,
        "test_process_exit_zero": owner_complete and owner.get("returncode") == 0,
        "test_owner_cleanup_complete": owner.get("cleanup", {}).get("complete") is True,
        "both_native_test_families_pass_without_skips": bool(summary and summary.get("status") == "PASS"
            and summary.get("tests") == summary.get("discovered") and summary.get("skips") == 0
            and summary.get("expected_failures") == 0 and summary.get("unexpected_successes") == 0
            and set(summary.get("required_test_ids", {})) == set(MODULES)),
        "isolated_test_python_without_site_or_bytecode": bool(summary
            and all(summary.get("python", {}).get(key) is True
                    for key in ("isolated", "no_site", "dont_write_bytecode"))),
        "compiler_cold_and_nested_bytes_preserved": (compiler.read_bytes() == compiler_raw
            and cold_report.read_bytes() == cold_raw and nested_path.read_bytes() == nested_raw
            and nested_compiler.read_bytes() == compiler_raw),
        "complete_source_contract_preserved": current_sources() == sources,
        "no_bytecode_cache_created": not any(ROOT.rglob("__pycache__")),
    }
    fixture_pins = {}
    if options is not None:
        original_pass = all(checks.values())
        checks["selected_builder_and_three_native_fixtures_preserved"] = False
        if original_pass:
            admission.check()
            for parent, role in (("object", "object"), ("linker", "object"), ("linker", "linker")):
                folder = output / (parent + "-fixture") / role
                fixture_pins[parent + "/" + role] = verify_fixture(
                    folder, role, source_builder_manifest_sha256, cold_raw, sources)
            checks["selected_builder_and_three_native_fixtures_preserved"] = (
                fixture_pins["object/object"] == fixture_pins["linker/object"])
    report = {
        "schema": "hepta.hia.core-loan-modules-qualification.v1",
        "status": "CORE_LOAN_MODULES_POST_COLD_PASS" if all(checks.values()) else "FAIL",
        "checks": checks, "checkout": checkout, "source_manifest": sources,
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest(),
        "nested_report_sha256": sha256(nested_raw).hexdigest(),
        "original_nested_checks": len(original_checks),
        "original_nested_check_names_sha256": sha256(json.dumps(sorted(original_checks),
            separators=(",", ":")).encode()).hexdigest(),
        "required_modules": list(MODULES), "test_summary": summary,
        "environment_keys": sorted(environment), "process_owner": owner,
        "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
        "prototype_environment_used": False, "cold_started_recursively": False,
        "compiler_limits_changed": False, "production_activated": False,
    }
    if options is not None:
        report.update(native_fixture_manifest_sha256=fixture_pins,
                      source_builder_manifest_sha256=source_builder_manifest_sha256)
    path = output / "qualification.json"
    path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-builder-manifest", type=Path, help="select the native v3 fixtures")
    parser.add_argument("--source-builder-manifest-sha256")
    args = parser.parse_args()
    report = qualify(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                     source_builder_manifest=args.source_builder_manifest,
                     source_builder_manifest_sha256=args.source_builder_manifest_sha256)
    print(json.dumps({"status": report["status"], "output": str(args.output),
                      "checks_passed": sum(report["checks"].values()),
                      "checks_total": len(report["checks"])}, sort_keys=True))
    raise SystemExit(0 if report["status"] == "CORE_LOAN_MODULES_POST_COLD_PASS" else 1)


if __name__ == "__main__":
    main()
