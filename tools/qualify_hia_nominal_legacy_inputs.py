"""Actual complete native admission through legacy proof composition.

All program inputs and proposals are ordinary valid examples. Six SMT-facing
entries use their existing zero solver budget and keep their original timeout
outcomes. Leaf expansion and strict resource-contract replay complete normally.
No solver diagnostic or adversarial reproduction is part of this component.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import traceback
from unittest.mock import patch

from hepta import hia_nominal_program_native as native
from hepta.hia_nominal_program_observation import NominalProgramCapture, _OBSERVERS, _PROOF_CAPTURE
from hepta.hia_optimization import DEFAULT_POLICY, _digest, verify_optimization
from hepta.hia_guarded_optimization import propose_guarded_reduction, verify_guarded_optimization
from hepta.hia_narrowing import (
    propose_modular_narrowing, verify_modular_narrowing,
    propose_guarded_narrowing, verify_guarded_narrowing,
)
from hepta.hia_reduction import propose_reduction_pipeline, verify_reduction_pipeline
from hepta.hia_initialization import verify_initialization_coverage
from hepta.hia_call_expansion import (
    propose_leaf_call_expansion, verify_leaf_call_expansion,
    propose_expanded_guarded, verify_expanded_guarded,
)
from hepta.hia_optimization_contract import (
    POLICY_SCHEMA, _wire, qualify_expansion_contract,
    validate_expansion_contract, execute_contracted_expansion,
)
from tests.hia_nominal_legacy_cases import leaf_program, counted_program, initialized_buffer_program
from tools.qualify_hia_nominal_default_admission import (
    ROOT, SUPPORT as DEFAULT_SUPPORT, clean_environment, pin, run as qualify_default,
)

PREDECESSOR = "d7f819fc5346cf10731dcc29acad085e85259ad3"
PRODUCTION = (
    "hepta/hia_optimization.py", "hepta/hia_guarded_optimization.py",
    "hepta/hia_narrowing.py", "hepta/hia_reduction.py",
    "hepta/hia_call_expansion.py", "hepta/hia_optimization_contract.py",
    "hepta/hia_initialization.py",
)
SUPPORT = (*DEFAULT_SUPPORT, *PRODUCTION,
    "tests/hia_nominal_legacy_cases.py", "tests/test_hia_nominal_legacy_observation.py",
    "tools/qualify_hia_nominal_legacy_inputs.py")


def prepare():
    loop, calls, leaf = counted_program(), counted_program(call=True), leaf_program()
    return {"loop": loop, "calls": calls, "leaf": leaf,
        "guard": propose_guarded_reduction(loop, maximum=16),
        "narrow": propose_modular_narrowing(loop),
        "chain": propose_guarded_narrowing(loop, maximum=16),
        "pipeline": propose_reduction_pipeline(loop, maximum=16),
        "expand": propose_leaf_call_expansion(leaf, callees=["scale"]),
        "expanded_guard": propose_expanded_guarded(calls, callees=["byte_of"], maximum=16)}


def check(prepared):
    loop, leaf, calls = (prepared[name] for name in ("loop", "leaf", "calls"))
    policy = {**DEFAULT_POLICY, "timeout_ms": 0}
    results = {
        "optimization": verify_optimization(loop, prepared["narrow"]["candidate_core"], policy),
        "guarded": verify_guarded_optimization(loop, prepared["guard"], policy),
        "modular-narrowing": verify_modular_narrowing(loop, prepared["narrow"], policy),
        "guarded-narrowing": verify_guarded_narrowing(loop, prepared["chain"], policy),
        "reduction-pipeline": verify_reduction_pipeline(loop, prepared["pipeline"], policy),
        "leaf-expansion": verify_leaf_call_expansion(leaf, prepared["expand"]),
        "expanded-guarded": verify_expanded_guarded(calls, prepared["expanded_guard"], policy),
    }
    quota = {"schema": POLICY_SCHEMA, "budget_mode": "both_fit_same_quotas",
        "max_allocator_interactions": 0, "max_vm_ticks": 100,
        "max_call_depth": 2, "max_live_heap_bytes": 0}
    receipt = qualify_expansion_contract(leaf, prepared["expand"], function="calculate",
                                         arguments=[17], policy=quota)
    replay = validate_expansion_contract(leaf, prepared["expand"], receipt,
                                        function="calculate", arguments=[17], policy=quota)
    execution = execute_contracted_expansion(leaf, prepared["expand"], "calculate", [17],
                                             policy=quota, receipt=receipt)
    if execution["execution"]["status"] != "returned" or execution["execution"]["result"] != 51:
        raise AssertionError("ordinary contracted execution did not return 51")
    results.update(resource_contract=receipt, strict_contract_replay=replay,
                   contracted_execution=execution["contract"])
    for name, value in results.items():
        status = ("verified" if name == "leaf-expansion" else
                  "qualified_finite_expansion_resource_contract" if name in {
                      "resource_contract", "strict_contract_replay", "contracted_execution"} else "timeout")
        if value["status"] != status:
            raise AssertionError("ordinary profile outcome differs: " + name)
    initialization = verify_initialization_coverage(initialized_buffer_program())
    if (len(initialization["functions"]) != 1
            or initialization["functions"][0]["eligible"] is not True):
        raise AssertionError("ordinary complete buffer initialization was not recognized")
    results["initialization-coverage"] = initialization
    return results, execution["execution"]


def check_digest(name, value):
    if "verification_sha256" in value:
        excluded = {"verification_sha256"}
        if name in {"leaf-expansion", "expanded-guarded"}:
            excluded.add("verification_wall_ns")
        actual = _digest({key: item for key, item in value.items() if key not in excluded})
        if actual != value["verification_sha256"]:
            raise AssertionError("original proof digest did not bind its actual inputs: " + name)
    if "sha256" in value:
        actual = sha256(_wire({key: item for key, item in value.items() if key != "sha256"})).hexdigest()
        if actual != value["sha256"]:
            raise AssertionError("original resource contract digest differs: " + name)


def run(output, compiler, manifest, build_report):
    if output.exists():
        raise ValueError("fresh qualifier output required")
    output.mkdir(mode=0o700)
    captured = {name: (ROOT / name).read_bytes() for name in
                dict.fromkeys((*native.SOURCE_FILES, *SUPPORT))}
    manifest_raw, build_raw, compiler_raw = (path.read_bytes() for path in (manifest, build_report, compiler))
    report = {"schema": "hepta.hia.nominal-legacy-input-component.v1", "status": "RUNNING",
        "predecessor": PREDECESSOR, "scope": "CURRENT_SOURCE_NATIVE_COMPONENT",
        "inputs": {name: pin(raw) for name, raw in captured.items()},
        "manifest": pin(manifest_raw), "development_build_report": pin(build_raw),
        "compiler": pin(compiler_raw), "whole_HIA_language_self_hosted": False,
        "whole_native_delivery_qualified": False, "installed_package_qualified": False,
        "matching_source_cold_qualified": False, "solver_diagnostics_executed": False,
        "zero_solver_budget_is_equivalence_proof": False}
    result_path = output / "report.json"
    try:
        current_default = qualify_default(output / "current-default", compiler,
                                          manifest=manifest, build_report=build_report)
        default = json.loads(current_default.read_bytes())
        if default["status"] != "PASS" or default["total_actual_native_admissions"] != 65:
            raise AssertionError("current-source ordinary default component did not pass")
        selection = native._Selection(manifest, sha256(manifest_raw).hexdigest())
        reference_environment = {**clean_environment(), native.SELECTOR: "", native.PIN_SELECTOR: ""}
        with patch.dict(os.environ, reference_environment, clear=True):
            reference_prepared = prepare()
            reference, reference_execution = check(reference_prepared)
        environment = {**clean_environment(), native.SELECTOR: str(manifest),
                       native.PIN_SELECTOR: sha256(manifest_raw).hexdigest()}
        before, previous = _OBSERVERS.get(), _PROOF_CAPTURE.get()
        with patch.dict(os.environ, environment, clear=True):
            capture = NominalProgramCapture()
            token = _OBSERVERS.set((*_OBSERVERS.get(), capture.observe))
            try:
                prepared = prepare()
                if prepared != reference_prepared:
                    raise AssertionError("actual native proposal inputs differ from ordinary reference")
                observed, execution = check(prepared)
                records = capture.check()
            finally:
                _OBSERVERS.reset(token)
        if _OBSERVERS.get() != before or _PROOF_CAPTURE.get() is not previous:
            raise AssertionError("legacy entries leaked their observation scope")
        for name, value in observed.items():
            if (value.get("status"), value.get("reason")) != (reference[name].get("status"), reference[name].get("reason")):
                raise AssertionError("existing profile changed: " + name)
            if name == "initialization-coverage" and value["functions"] != reference[name]["functions"]:
                raise AssertionError("ordinary CFG initialization witnesses changed")
            programs = value.get("native_programs")
            if not programs:
                raise AssertionError("actual program inputs were omitted: " + name)
            for program in programs:
                if (program["executable_sha256"] != selection.value["executable_sha256"]
                        or program["selection_sha256"] != selection.sha256
                        or program["source_sha256"] != selection.value["source_sha256"]
                        or program["serialized_evidence_is_authority"] is not False
                        or "mapped_image_sha256" in program):
                    raise AssertionError("actual complete program observation differs: " + name)
            check_digest(name, value)
        if (len(records) != 36 or execution["result"] != reference_execution["result"]
                or any((ROOT / name).read_bytes() != raw for name, raw in captured.items())
                or manifest.read_bytes() != manifest_raw or build_report.read_bytes() != build_raw
                or compiler.read_bytes() != compiler_raw):
            raise AssertionError("component inputs or actual observation count changed")
        selection.check()
        report.update(status="PASS", consumers=len(observed), observations=observed,
            execution=execution, legacy_actual_native_admissions=len(records),
            current_default_report=pin(current_default.read_bytes()),
            current_default_native_admissions=default["total_actual_native_admissions"],
            total_actual_native_admissions=default["total_actual_native_admissions"] + len(records),
            original_profiles_preserved=True, original_digests_bind_program_observation=True,
            strict_contract_replay_passed=True, actual_program_records=records,
            reference_and_native_proposals_equal=True, terminal_inputs_unchanged=True)
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error),
                      traceback=traceback.format_exc())
        raise
    finally:
        result_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return result_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--program-manifest", type=Path, required=True)
    parser.add_argument("--build-report", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.output, args.compiler, args.program_manifest.resolve(strict=True),
              args.build_report.resolve(strict=True)))
