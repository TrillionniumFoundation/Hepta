"""Observe the actual M3-produced Core helper with the original functional corpus.

Package controls never map an image. Each actual Core case uses its own
wall20/cleanup3 owner and forbids hosted declaration/body verification.
Ordinary Worker and Rust/MCP qualification remain separate.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_generation_core_producer as policy
from hepta import hia_module_compiler_v9_capacity_v97_producer as module
from hepta.hia_program import HIAProgramRejected, verify_program
from tools.hia_word_memory_cases import owned_program
from tools.hia_selfhost_process_owner import run_owned
from experiments.hia_compiler_modules_v9_generations import run as generation
from experiments.hia_compiler_modules_v9_worker.capacity_v97 import run_core_controls as reference

save = generation.save


def source_identity(expected_head):
    raw, captures = policy.capture_sources()
    return generation.git_identity(ROOT, clean=True, expected_head=expected_head), raw, captures


def validate_complete_compiler(checked):
    """Verify the full input against the frozen v97 reference before using it."""
    reference.require_complete_compiler_reference()
    document = checked.as_dict()
    counts = (len(document['functions']), sum(len(f['blocks']) for f in document['functions']),
              sum(len(b['ops']) for f in document['functions'] for b in f['blocks']))
    policy.require(counts == (126, 1520, 8057) and 'exports' not in document
                   and len(checked.canonical_bytes) == reference.COMPLETE_COMPILER_CORE_BYTES
                   and checked.sha256 == reference.COMPLETE_COMPILER_CORE_SHA256,
                   'complete capacity-v97 compiler bodies changed')
    return document, counts


def case_failure(case, owner):
    return (f"native case {case} failed ownership or completion checks "
            f"(status={owner.get('status')}, returncode={owner.get('returncode')}, "
            f"timed_out={owner.get('timed_out')}, "
            f"exit_observed_before_deadline={owner.get('exit_observed_before_deadline')})")


def native_case(args):
    policy.require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
        'native control requires the original isolated owned interpreter')
    policy.require(not any(key.startswith(('HEPTA_', 'HIA_')) for key in os.environ),
        'ambient native owner refused')
    before, source_raw, _ = source_identity(args.expected_head)
    report = {'schema':'hepta.audit.current-v9-capacity-v97-generation-native-core-functional-case.v1',
        'case':args.native_case, 'head':args.expected_head, 'status':'PENDING',
        'manifest_sha256':args.manifest_sha256,
        'host_declaration_and_body_functions_forbidden':True,
        'rust_mcp_exercised':False, 'ordinary_worker_exercised':False,
        'generated_object_invocations':0}
    with policy.module_compiler_v9_generation_core_scope(args.manifest, args.manifest_sha256) as producer:
        binding = producer.composition.identity()
        report['native_core_installation'] = binding
        with (patch('hepta.hia_program._primitive_structure',
                    side_effect=AssertionError('host declaration policy called')),
              patch('hepta.hia_program._verify_function',
                    side_effect=AssertionError('host body policy called'))):
            if args.native_case == 'words':
                checked = verify_program(owned_program())
                observation = producer.core_admission_evidence(checked)
                policy.validate_observation(observation, checked, binding)
                old = verify_program(reference.small_program())
                old_observation = producer.core_admission_evidence(old)
                report['positive_observations'] = [observation, old_observation]
                policy.require(observation['observation_scope'] == old_observation['observation_scope']
                    and old_observation['invocation'] == observation['invocation'] + 1,
                    'actual native observations lost their original owner sequence')
                report['retained_observation_rejections'] = reference.reject_observations(observation, checked, binding)
                report['native_input_rejections'] = []
                for label, value, expected in reference.rejected_inputs():
                    try:
                        verify_program(value)
                    except HIAProgramRejected as error:
                        policy.require(error.code == expected, 'native Core rejected another input boundary: ' + label)
                        report['native_input_rejections'].append({'name':label,
                            'code':error.code, 'message':str(error)})
                    else:
                        raise AssertionError('native Core accepted invalid input: ' + label)
                # A changed selector must fail before the existing image can
                # be invoked or host declaration/body policy can be reached.
                with patch.dict(os.environ, {policy.core.SELECTOR: str(producer.composition.core_manifest_path) + '.missing'}):
                    try:
                        producer.core_admission_evidence(checked)
                    except ValueError as error:
                        policy.require('selector' in str(error) or 'selection' in str(error),
                            'missing owner failed at an unrelated boundary')
                        report['missing_owner_refusal'] = {'type':type(error).__name__, 'message':str(error)}
                    else:
                        raise AssertionError('changed Core selector fell back')
                producer.check_selection()
            else:
                from hepta.hia_agent_assembly import assemble_program
                source = module._read(ROOT / 'examples/hia_bootstrap/selfhost.hepta', module.SOURCE_FILE_LIMIT).raw
                policy.require(policy.digest(source) == module.SOURCE_SHA, 'complete compiler source changed')
                checked = assemble_program(source)
                document, counts = validate_complete_compiler(checked)
                report['complete_compiler'] = {'source_sha256':policy.digest(source),
                    'canonical_core_sha256':checked.sha256, 'canonical_core_bytes':len(checked.canonical_bytes),
                    'functions':counts[0], 'blocks':counts[1], 'operations':counts[2],
                    'all_original_function_bodies_retained':True,
                    'scratch_sizes':list(policy.core.scratch_sizes(len(checked.canonical_bytes)))}
                if args.native_case == 'complete':
                    report['positive_observations'] = [producer.core_admission_evidence(checked)]
                else:
                    borrowed = deepcopy(document)
                    borrowed['exports'] = ['f0']
                    policy.require(borrowed['functions'] == document['functions'], 'borrowed control removed a compiler body')
                    try:
                        verify_program(borrowed)
                    except HIAProgramRejected as error:
                        policy.require(error.code == 'E_HIA_TYPE'
                            and str(error) == 'E_HIA_TYPE: public exports cannot carry resource descriptors',
                            'complete borrowed export failed at another Core boundary')
                        report['borrowed_export_refusal'] = {'code':error.code, 'message':str(error)}
                    else:
                        raise AssertionError('borrowed compiler entry was accepted')
        producer.check_selection()
    after, current, _ = source_identity(args.expected_head)
    policy.require(after == before and current == source_raw, 'native Core functional source changed')
    report.update(status='ACTUAL_M3_NATIVE_CORE_CASE_PASS', source_unchanged=True,
        source_map_sha256=policy.digest(source_raw))
    save(args.output / 'result.json', policy.canonical(report))
    print(json.dumps({'status':report['status'], 'case':args.native_case}, sort_keys=True), flush=True)


def changed_package(original_files, original_value, name):
    files, value = dict(original_files), deepcopy(original_value)
    if name == "release-claim":
        value["qualification"] = "release"
    elif name == "old-M0-Core-profile":
        value["profile"] = policy.core_policy.PROFILE
    elif name == "extra-file":
        value["files"]["extra.json"] = {"bytes": 1, "sha256": "0" * 64}
        return files, value
    elif name == "foreign-checkout":
        value["checkout"]["head"] = "0" * 40
    elif name == "missing-nine-field-custody":
        value["module_manifest_pin"]["identity"].pop(4)
    elif name == "whole-worker-claim":
        value["scope"]["whole_worker_self_hosted"] = True
    elif name == "current-source":
        source = policy.decode(files["core-source-map.json"])
        source["files"][policy.BUILDER]["sha256"] = "0" * 64
        files["core-source-map.json"] = policy.wire(source)
        value["source_map_sha256"] = policy.digest(files["core-source-map.json"])
    elif name == "wrong-helper":
        helper = policy.decode(files["core-helpers.json"])
        helper["helpers"][0]["selector"] = "HEPTA_HIA_OTHER_MANIFEST"
        files["core-helpers.json"] = policy.wire(helper)
    elif name == "cold-substitution":
        manifest = policy.decode(files["core-admission.manifest.json"])
        manifest["compiler_sha256"] = module.COLD_IMAGE_SHA
        files["core-admission.manifest.json"] = policy.wire(manifest)
        files["core-helpers.json"] = policy.wire(policy.helper_value(policy.digest(files["core-admission.manifest.json"])))
    elif name == "unknown-owner":
        proof = policy.decode(files["core-build.json"])
        proof["owner"]["status"] = "UNKNOWN"
        files["core-build.json"] = policy.wire(proof)
    elif name == "native-window":
        native = policy.decode(files["core-native.json"])
        request = policy.decode(files["core-process-request.json"])
        native["observations"][0]["native_finished_ns"] = request["deadline_ns"]
        files["core-native.json"] = policy.wire(native)
        proof = policy.decode(files["core-build.json"])
        proof["native_sha256"] = policy.digest(files["core-native.json"])
        files["core-build.json"] = policy.wire(proof)
    elif name == "full-output-tail":
        raw = bytearray(files[policy.STORAGE_FILES[0]])
        raw[-17] ^= 1
        files[policy.STORAGE_FILES[0]] = bytes(raw)
    else:
        raise AssertionError("unknown package control")
    value["files"] = {name: {"bytes": len(raw), "sha256": policy.digest(raw)} for name, raw in files.items()}
    return files, value


def publish_copy(output, files, value):
    folder = output / "installation-files"
    folder.mkdir(mode=0o700, parents=True)
    for name, raw in files.items():
        save(folder / name, raw)
    raw = policy.wire(value)
    path = folder / policy.MANIFEST_NAME
    save(path, raw)
    return path, policy.digest(raw)


def run(args):
    require_paths(args, native=False)
    before, source_raw, captures = source_identity(args.expected_head)
    selection = policy.ModuleV9GenerationCoreSelection(args.manifest, args.manifest_sha256)
    policy.require(selection.module_selection.checkout == before, "Core controls must use their original M3 source checkout")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    save(args.output / "source-before.json", source_raw)
    report = {"schema": "hepta.audit.current-v9-capacity-v97-generation-native-core-controls.v1", "status": "HOLD",
        "head": args.expected_head, "manifest_sha256": args.manifest_sha256, "source_checkout": before,
        "package_positives": [], "package_rejections": [], "native_cases": [],
        "scope": {"native_case_wall_seconds": 20, "cleanup_seconds": 3,
            "host_declaration_and_body_functions_forbidden_in_native_cases": True,
            "input_bytes_limit": 8388608, "nodes_limit": 262144, "depth_limit": 64,
            "functions_limit": 1024, "blocks_per_function_limit": 4096,
            "rust_mcp_exercised": False, "ordinary_worker_exercised": False,
            "copied_package_restores_physical_custody": False, "all_input_refinement_proved": False,
            "generated_object_invocations": 0}}
    failure = None
    try:
        files = {name: policy.read_artifact(args.manifest.parent / name).raw for name in policy.FILES}
        value = deepcopy(selection.value)
        report["package_positives"].append({"name": "original-M3-Core-builder-package", "identity": selection.identity()})
        copy_path, copy_pin = publish_copy(args.output / "same-bytes", files, value)
        copied = policy.ModuleV9GenerationCoreSelection(copy_path, copy_pin)
        policy.require(copied.identity() == selection.identity(), "copied package lost its exact original references")
        report["package_positives"].append({"name": "same-bytes-original-custody-retained", "identity": copied.identity()})
        for name in ("release-claim", "old-M0-Core-profile", "extra-file", "foreign-checkout",
                "missing-nine-field-custody", "whole-worker-claim", "current-source", "wrong-helper",
                "cold-substitution", "unknown-owner", "native-window", "full-output-tail"):
            changed_files, changed_value = changed_package(files, value, name)
            path, pin = publish_copy(args.output / name, changed_files, changed_value)
            try:
                policy.ModuleV9GenerationCoreSelection(path, pin)
            except (policy.SelfhostBuildRejected, ValueError) as error:
                report["package_rejections"].append({"name": name, "type": type(error).__name__,
                    "code": getattr(error, "code", None), "message": str(error), "repinned_outer_sha256": pin})
            else:
                raise AssertionError("changed Core package accepted: " + name)
        for case in ("words", "complete", "borrowed-export"):
            directory = args.output / ("native-" + case)
            directory.mkdir(mode=0o700)
            owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                "--manifest", str(args.manifest), "--manifest-sha256", args.manifest_sha256,
                "--expected-head", args.expected_head, "--output", str(directory), "--native-case", case],
                cwd=ROOT, env=generation.CLEAN_ENV, stdout_path=directory / "stdout.raw",
                stderr_path=directory / "stderr.raw", receipt_path=directory / "owner.json",
                qualification_seconds=20, cleanup_seconds=3)
            row = {"case": case, "owner": owner, "directory": directory.name}
            report["native_cases"].append(row)
            policy.require(module.completed_owner(owner), case_failure(case, owner))
            raw = module._read(directory / "result.json", policy.LIMIT).raw
            result = policy.decode(raw)
            policy.require(result.get("status") == "ACTUAL_M3_NATIVE_CORE_CASE_PASS" and
                result.get("head") == args.expected_head and result.get("case") == case and
                result.get("manifest_sha256") == args.manifest_sha256 and
                result.get("source_map_sha256") == policy.digest(source_raw) and
                result.get("source_unchanged") is True and result.get("native_core_installation") == selection.identity(),
                "actual M3 Core case result differs")
            row.update(result_sha256=policy.digest(raw), result=result)
        selection.check()
        policy.generation.check_snapshots([(item, module.SOURCE_FILE_LIMIT) for item in captures])
        after, current, _ = source_identity(args.expected_head)
        policy.require(after == before and current == source_raw, "M3 Core control source changed")
        report.update(status="ACTUAL_CURRENT_M3_NATIVE_CORE_CONTROLS_PASS",
                      source_checkout_after=after, source_unchanged=True)
    except BaseException as error:
        failure = error
        report.update(status="HOLD", error={"type": type(error).__name__, "message": str(error)})
        raise
    finally:
        final_error = None
        try:
            after, current, _ = source_identity(args.expected_head)
            save(args.output / "source-after.json", current)
            report["source_checkout_after"] = after
            report["source_unchanged"] = after == before and current == source_raw
            policy.require(report["source_unchanged"], "M3 Core control source changed before completion")
        except BaseException as error:
            final_error = error
            report.update(status="HOLD", source_unchanged=False,
                          source_after_error={"type": type(error).__name__, "message": str(error)})
        save(args.output / "report.json", policy.wire(report))
        print(json.dumps({"status": report["status"], "package_positives": len(report["package_positives"]),
            "package_rejections": len(report["package_rejections"]), "native_cases": len(report["native_cases"])},
            sort_keys=True), flush=True)
        if final_error is not None and failure is None:
            raise final_error


def require_paths(args, *, native):
    policy.require(generation.valid_digest(args.expected_head, 40) and
                   generation.valid_digest(args.manifest_sha256, 64), "exact Core control HEAD and manifest pin required")
    policy.require(args.manifest.is_absolute() and args.manifest.resolve(strict=True) == args.manifest,
                   "canonical original Core control manifest required")
    if native:
        policy.require(args.output.is_absolute() and args.output.resolve(strict=True) == args.output and
                       args.output.is_dir() and ROOT not in args.output.parents,
                       "original external native Core case directory required")
    else:
        generation.validate_external_paths(ROOT, args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native-case", choices=("words", "complete", "borrowed-export"))
    args = parser.parse_args()
    policy.require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and
        not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ),
        "isolated no-site no-bytecode controls without ambient selectors required")
    require_paths(args, native=bool(args.native_case))
    if args.native_case:
        native_case(args)
    else:
        run(args)


if __name__ == "__main__":
    main()
