"""Positive full native controls for ordinary composite verification.

The explicit route executes a current source-bound development program. The
package-dispatch probe returns that same independently admitted program from
the package factory; it deliberately does not simulate or claim a cold wheel.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import traceback
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_nominal_program_native as native
from hepta import hia_program as program
from hepta import hia_program_selfhost as process
from tests.hia_nominal_default_cases import cases
from tests.hia_nominal_program_fixture import build_fixture
from tools.build_hia_nominal_constructor import COMPONENTS, TRANSPORT_TEMPLATES
from tools.build_hia_sqlite_pager import EMBED_SOURCE

ROOT = Path(__file__).resolve().parents[1]
SUPPORT = (
    "hepta/hia_program.py", "hepta/hia_nominal_program_native.py",
    "hepta/hia_nominal_program_observation.py", "hepta/hia_core_admission_sources.py",
    "hepta/hia_verified_input_identity.py", "hepta/hia_current_checker_identity.py",
    "hepta/hia_scalar_proof_contract.py", "hepta/hia_translation_validation.py",
    "hepta/hia_scalar_call_validation.py", "hepta/hia_bounded_unroll.py",
    "hepta/hia_scalar_totality.py",
    "tests/hia_nominal_default_cases.py", "tests/test_hia_nominal_default_admission.py",
    "tests/test_hia_nominal_program_observation.py",
    "tools/qualify_hia_nominal_default_admission.py",
    "docs/HIA_WHOLE_SELFHOST_CODE_AUDIT_20261211.md",
    "tests/hia_nominal_program_fixture.py", "tests/test_hia_program.py",
    "tests/test_hia_program_composite.py", "tests/test_hia_partial_record.py",
    "examples/hia_recursive_chain/composite_v2.hepta",
)
COMPILER = {"bytes": 646696,
    "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def clean_environment():
    return {name: value for name, value in os.environ.items()
            if not name.startswith("HEPTA_HIA_")}


def proof_entries(document, function):
    from hepta.hia_translation_validation import validate_translation
    from hepta.hia_scalar_call_validation import validate_scalar_calls
    from hepta.hia_bounded_unroll import validate_bounded_translation
    from hepta.hia_scalar_totality import validate_scalar_totality, validate_scalar_call_totality

    return (
        ("translation", validate_translation, (document, document), {"function": function}),
        ("scalar-calls", validate_scalar_calls, (document, document), {"function": function}),
        ("bounded-translation", validate_bounded_translation, (document, document),
         {"function": function, "max_backedges": 1}),
        ("scalar-totality", validate_scalar_totality, (document,), {"function": function}),
        ("scalar-call-totality", validate_scalar_call_totality, (document,), {"function": function}),
    )


def observe_proof_inputs(manifest, manifest_raw, selection, expected, reference_environment):
    """Actual process/source observations, with no function or owner substitution."""
    from hepta.hia_verified_input_identity import input_execution_scope
    from hepta.hia_current_checker_identity import checker_scope
    from hepta.hia_nominal_program_observation import _OBSERVERS
    from hepta.hia_scalar_proof_contract import _PROGRAM_CAPTURE, same_scalar_proof_scope

    _, document, checked = expected[0]
    function = sorted(checked.scalar_entrypoints)[0]
    reference = {}
    with patch.dict(os.environ, reference_environment, clear=True):
        for name, entry, args, kwargs in proof_entries(document, function):
            result = entry(*args, **kwargs)
            reference[name] = result["status"], result["reason"]
    environment = {**clean_environment(), native.SELECTOR: str(manifest),
                   native.PIN_SELECTOR: sha256(manifest_raw).hexdigest()}
    observations, calls = [], 0
    def accept(name, records, value):
        nonlocal calls
        if not records or any(record["executable_sha256"] != selection.value["executable_sha256"]
                              or record["source_sha256"] != selection.value["source_sha256"]
                              or record["selection_sha256"] != selection.sha256
                              or record["serialized_evidence_is_authority"] is not False
                              or "mapped_image_sha256" in record for record in records):
            raise AssertionError("complete native program observation differs: " + name)
        calls += len(records)
        observations.append({"consumer": name, "status": "PASS", "execution": value})
    before, previous = _OBSERVERS.get(), _PROGRAM_CAPTURE.get()
    with patch.dict(os.environ, environment, clear=True):
        with input_execution_scope() as scope:
            result = program.verify_program(document)
            if result != checked:
                raise AssertionError("input scope changed ordinary admission")
            value = scope.finish()
        accept("verified-input", value.get("native_programs"), value)
        with checker_scope(("hia_program.py",)) as scope:
            result = program.verify_program(document)
            if result != checked:
                raise AssertionError("current checker scope changed ordinary admission")
            value = scope.finish()
        accept("current-checker", value.get("observed_native_programs"), value)
        for name, entry, args, kwargs in proof_entries(document, function):
            value = entry(*args, **kwargs)
            if (value["status"], value["reason"]) != reference[name]:
                raise AssertionError("native admission changed the existing proof profile: " + name)
            if "native_program_identity_error" in value["checker"]:
                raise AssertionError("terminal program observation failed: " + name)
            if not same_scalar_proof_scope(json.loads(json.dumps(value)), value):
                raise AssertionError("fresh actual program scope does not roundtrip: " + name)
            accept(name, value["checker"].get("native_programs"), value)
    if _OBSERVERS.get() != before or _PROGRAM_CAPTURE.get() is not previous:
        raise AssertionError("ordinary proof entries leaked their observation scope")
    return observations, calls


def run(output, compiler, *, manifest=None, build_report=None):
    if output.exists():
        raise ValueError("fresh qualifier output required")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.nominal-default-admission-component.v1",
        "status": "RUNNING", "scope": "CURRENT_SOURCE_NATIVE_COMPONENT",
        "whole_HIA_language_self_hosted": False,
        "whole_native_delivery_qualified": False,
        "installed_package_qualified": False,
        "matching_source_cold_qualified": False,
        "reference_domain": "explicit empty complete selectors",
        "package_dispatch_probe": "package factory only returns the actual independently admitted development program; wheel RECORD/cold selection is not simulated",
        "native_process_results_mocked": False}
    path = output / "report.json"
    captured = {name: (ROOT / name).read_bytes() for name in
                dict.fromkeys((*native.SOURCE_FILES, *SUPPORT))}
    report["inputs"] = {name: pin(raw) for name, raw in captured.items()}
    compiler_raw = compiler.read_bytes()
    if pin(compiler_raw) != COMPILER:
        raise ValueError("retained current native compiler identity differs")
    report["compiler"] = pin(compiler_raw)
    try:
        if manifest is None:
            built = build_fixture(output / "constructor", compiler)
            manifest = built.manifest
            build_report = manifest.parent / "development-build.json"
        if build_report is None:
            raise ValueError("the actual development-build report is required")
        manifest = manifest.resolve(strict=True)
        manifest_raw, build_raw = manifest.read_bytes(), build_report.read_bytes()
        built = json.loads(build_raw)
        if (built.get("scope") != "DEVELOPMENT_ONLY"
                or built.get("matching_source_cold_claim") is not False
                or built.get("compiler_sha256") != COMPILER["sha256"]):
            raise ValueError("component construction must retain its actual development scope")
        for name, expected in built["source_sha256"].items():
            if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                raise ValueError("native construction source changed: " + name)
        selection = native._Selection(manifest, sha256(manifest_raw).hexdigest())
        if (selection.value["cold_report_sha256"] is not None
                or built["executable_sha256"] != selection.value["executable_sha256"]
                or selection.value["compiler_sha256"] != COMPILER["sha256"]):
            raise ValueError("native construction and admitted executable differ")
        receipts = list(manifest.parent.glob("*.receipt.json"))
        if len(receipts) != len(COMPONENTS) + len(TRANSPORT_TEMPLATES) + 1:
            raise ValueError("complete semantic/template compile receipt count differs")
        report["construction"] = {"manifest": pin(manifest_raw), "build_report": pin(build_raw),
            "executable": pin(selection.executable), "semantic_compiles": len(COMPONENTS),
            "template_compiles": len(TRANSPORT_TEMPLATES) + 1,
            "actual_compile_receipts": [pin(item.read_bytes()) for item in sorted(receipts)],
            "link_receipt": built["link_receipt"], "scope": built["scope"]}
        reference_environment = {**clean_environment(), native.SELECTOR: "", native.PIN_SELECTOR: ""}
        control_cases = cases(ROOT)
        expected = []
        with patch.dict(os.environ, reference_environment, clear=True):
            for name, document in control_cases:
                checked = program.verify_program(document)
                expected.append((name, document, checked))
        observations, native_calls, package_calls = [], [], []
        original_run = process._run
        def observed_run(*args, **kwargs):
            result, capture = original_run(*args, **kwargs)
            native_calls.append({"argv0": kwargs.get("argv0"),
                "input": pin(args[1]), "output": pin(result),
                "returncode": capture["returncode"]})
            return result, capture
        def actual_package(cls, *, optional=False):
            if cls is not native._Selection or optional is not True:
                raise AssertionError("ordinary optional package selection was not used")
            selection.check()
            package_calls.append(selection.sha256)
            return selection
        def forbidden(*_args, **_kwargs):
            raise AssertionError("retained semantic checker executed in selected native call")
        for route in ("explicit-complete-native", "package-dispatch-probe"):
            environment = clean_environment()
            if route == "explicit-complete-native":
                environment.update({native.SELECTOR: str(manifest),
                                    native.PIN_SELECTOR: sha256(manifest_raw).hexdigest()})
            with ExitStack() as scope:
                scope.enter_context(patch.dict(os.environ, environment, clear=True))
                scope.enter_context(patch.object(helpers, "_ACTIVE", None))
                scope.enter_context(patch.object(helpers, "_SCOPE_OWNER", None))
                scope.enter_context(patch("hepta.hia_program_composite.elaborate_program", forbidden))
                scope.enter_context(patch.object(program, "_primitive_structure", forbidden))
                scope.enter_context(patch.object(process, "_run", observed_run))
                if route == "package-dispatch-probe":
                    scope.enter_context(patch.object(native._Selection, "package", classmethod(actual_package)))
                for name, document, checked in expected:
                    forms = (("dict", document), ("canonical-bytes", checked.structured_bytes),
                             ("pretty-json-text", json.dumps(document, ensure_ascii=False, indent=2)),
                             ("verified-program-recheck", checked))
                    for form, value in forms:
                        before = len(native_calls)
                        result = program.verify_program(value)
                        if result != checked:
                            raise AssertionError("complete native canonical result differs: " + route + "/" + name + "/" + form)
                        if len(native_calls) != before + 1 or native_calls[-1]["returncode"] != 0:
                            raise AssertionError("ordinary positive verification did not execute one fresh native admission")
                        observations.append({"route": route, "case": name, "form": form,
                            "schema": document["schema"], "input": pin(result.structured_bytes),
                            "core": pin(result.canonical_bytes), "native_call": before, "status": "PASS"})
        proof_observations, proof_calls = observe_proof_inputs(
            manifest, manifest_raw, selection, expected, reference_environment)
        selection.check()
        if (manifest.read_bytes() != manifest_raw or build_report.read_bytes() != build_raw
                or compiler.read_bytes() != compiler_raw
                or any((ROOT / name).read_bytes() != raw for name, raw in captured.items())):
            raise ValueError("qualification source or native input changed")
        report.update(status="PASS", ordinary_positive_observations=len(observations),
            actual_native_admission_calls=len(native_calls),
            package_dispatch_calls=len(package_calls), observations=observations,
            native_calls=native_calls, native_and_reference_bytes_equal=True,
            retained_elaborator_calls=0, retained_primitive_checker_calls=0,
            terminal_inputs_unchanged=True, package_factory_probe_only=True)
        report.update(provenance_observations=proof_observations,
            actual_native_provenance_admissions=proof_calls,
            total_actual_native_admissions=len(native_calls) + proof_calls,
            complete_program_observed_separately_from_mmap=True,
            original_proof_profiles_preserved=True)
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error),
                      traceback=traceback.format_exc())
        raise
    finally:
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--program-manifest", type=Path)
    parser.add_argument("--build-report", type=Path)
    args = parser.parse_args()
    print(run(args.output, args.compiler, manifest=args.program_manifest,
              build_report=args.build_report))
