"""Compose the current v9 module install with its source-built HIA Core owner.

The original 38-call module package remains intact. Its same completed cold B3
compiles the existing Core owner through the original compiler child. The new
outer owner retains wall20/cleanup3; native compilation retains CPU10/256MiB/8MiB.
Functional Core and ordinary-worker qualification are separate required gates.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_producer as module
from hepta import hia_module_compiler_v9_core_producer as policy
from tools.hia_selfhost_process_owner import run_owned
from tools.qualify_hia_capability_trace import checkout_identity


def save(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o600)


def source_identity(expected_head, *, source_count_contract=policy.SOURCE_COUNT_V1):
    raw, captures = policy.capture_sources(source_count_contract=source_count_contract)
    state = checkout_identity(expected_head, required_sources=module._decode(raw)["files"])
    return state, raw, captures


def child(args):
    policy.require(not any(key.startswith("HEPTA_HIA_") for key in os.environ), "ambient native selection refused")
    identity, raw, captures = source_identity(args.expected_head, source_count_contract=args.source_count_contract)
    policy.require(policy.digest(raw) == args.source_map_sha256, "Core child source differs from its original request")
    selected = module.ModuleV9Selection(args.module_manifest, args.module_manifest_sha256)
    policy.require(selected.proof["head"] == args.expected_head, "module package belongs to another source head")
    from tools.build_hia_core_admission import build
    path = build(args.output, selected.base_path.parent / "cold-compiler.image.bin",
                 selected.base_path.parent / "cold-report.json")
    selected.check()
    after, after_raw, _ = source_identity(args.expected_head, source_count_contract=args.source_count_contract)
    policy.require(after == identity and after_raw == raw, "Core build source changed")
    for item in captures:
        policy.require(module._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "Core child source capture changed")
    print(json.dumps({"manifest": str(path), "manifest_sha256": policy.digest(path.read_bytes()),
                      "source_unchanged": True}), flush=True)


def build(args):
    policy.require(not any(key.startswith("HEPTA_HIA_") for key in os.environ), "ambient native selection refused")
    identity, source_raw, source_captures = source_identity(args.expected_head, source_count_contract=args.source_count_contract)
    selected = module.ModuleV9Selection(args.module_manifest, args.module_manifest_sha256)
    policy.require(selected.proof["head"] == args.expected_head, "module package belongs to another source head")
    output = args.output
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    save(output / "source-before.json", source_raw)
    _schema, _profile, _source_schema, build_schema = policy.source_count_schemas(args.source_count_contract)
    report = {"schema": build_schema, "status": "PENDING", "head": args.expected_head,
        "source_checkout": identity,
        "scope": policy.composition_scope(source_count_contract=args.source_count_contract)}
    result, failure = None, None
    try:
        core_output = output / "core-build"
        owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--child",
            "--module-manifest", str(args.module_manifest),
            "--module-manifest-sha256", args.module_manifest_sha256,
            "--expected-head", args.expected_head, "--source-map-sha256", policy.digest(source_raw),
            "--source-count-contract", args.source_count_contract,
            "--output", str(core_output)], cwd=ROOT, env={"PATH": os.defpath},
            stdout_path=output / "core-owner.stdout.log", stderr_path=output / "core-owner.stderr.log",
            receipt_path=output / "core-admission-owner.json", qualification_seconds=20)
        report["core_owner"] = owner
        policy.require(module.completed_owner(owner), "Core build owner did not complete within its original limits")
        selected.check()
        files, originals = {}, []
        for name in policy.MODULE_FILES:
            path = args.module_manifest if name == "module-manifest.json" else args.module_manifest.parent / name
            item = policy.read_artifact(path)
            files[name] = item.raw
            originals.append((item, False))
        aliases = {"core-admission.manifest.json": "manifest.json", "core-admission.build.json": "build.json"}
        generated = {"core-source-map.json", "core-helpers.json", "core-build-observation.json",
                     "core-admission-owner.json"}
        for name in policy.CORE_FILES:
            if name in generated:
                continue
            item = policy.read_artifact(core_output / aliases.get(name, name), allow_empty=name in policy.EMPTY_FILES)
            files[name] = item.raw
            originals.append((item, name in policy.EMPTY_FILES))
        item = policy.read_artifact(output / "core-admission-owner.json")
        originals.append((item, False))
        files["core-admission-owner.json"] = item.raw
        files["core-source-map.json"] = source_raw
        files["core-helpers.json"] = policy.canonical(policy.helper_value(policy.digest(files["core-admission.manifest.json"])))
        observation = {"schema": build_schema, "status": "CURRENT_V9_NATIVE_CORE_BUILT",
            "head": args.expected_head,
            "scope": policy.composition_scope(source_count_contract=args.source_count_contract),
            "source_map_sha256": policy.digest(source_raw),
            "module_manifest_sha256": args.module_manifest_sha256,
            "core_manifest_sha256": policy.digest(files["core-admission.manifest.json"]),
            "owner": owner, "source_unchanged": True,
            "original_output_reconciled_after_ECHILD": True,
            "physical_custody_restored_by_publication": False}
        files["core-build-observation.json"] = policy.canonical(observation)
        policy.require(set(files) == set(policy.FILES), "closed composition publication inventory required")
        # Actual original files are read after ECHILD. Validate complete output
        # and prefix before publishing copied bytes.
        policy.check_core_build(files, module._decode(source_raw)["files"], selected,
            source_count_contract=args.source_count_contract)
        after, after_raw, _ = source_identity(args.expected_head, source_count_contract=args.source_count_contract)
        policy.require(after == identity and after_raw == source_raw, "composition source changed")
        for item in source_captures:
            policy.require(module._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "original source capture changed")
        for item, empty in originals:
            policy.require(policy.read_artifact(item.path, allow_empty=empty) == item, "original Core build artifact changed")
        install = output / "installation-files"
        install.mkdir(mode=0o700)
        pins = {}
        for name in policy.FILES:
            raw = files[name]
            policy.require(len(raw) <= policy.LIMIT and (bool(raw) or name in policy.EMPTY_FILES),
                           "composition file exceeds its existing bound")
            save(install / name, raw)
            pins[name] = {"bytes": len(raw), "sha256": policy.digest(raw)}
        (install / "hia-core-json").chmod(0o700)
        manifest = policy.composition_manifest_value(policy.digest(source_raw), pins,
            source_count_contract=args.source_count_contract)
        manifest_raw = policy.canonical(manifest)
        path = install / "module-core-manifest.json"
        save(path, manifest_raw)
        admitted = policy.ModuleV9CoreSelection(path, policy.digest(manifest_raw))
        result = {"status": "CURRENT_V9_NATIVE_CORE_COMPOSITION_PUBLISHED", "manifest": str(path),
            "manifest_sha256": policy.digest(manifest_raw), "composition": admitted.identity(),
            "existing_module_native_calls": 38, "new_core_native_compile_calls": 1,
            "functional_native_core_qualification_passed": False,
            "ordinary_worker_qualification_passed": False, "rust_mcp_qualification_passed": False}
        save(output / "installation-result.json", policy.canonical(result))
        report.update(status="CURRENT_V9_NATIVE_CORE_COMPOSITION_PUBLISHED", result=result,
                      source_unchanged=True)
    except BaseException as exc:
        failure = exc
        report.update(status="FAIL", error={"type": type(exc).__name__, "message": str(exc)})
        raise
    finally:
        final_error = None
        try:
            final_identity, current, _ = source_identity(args.expected_head,
                source_count_contract=args.source_count_contract)
            save(output / "source-after.json", current)
            report["source_checkout_after"] = final_identity
            report["source_unchanged"] = current == source_raw and final_identity == identity
            policy.require(report["source_unchanged"], "composition checkout changed before completion")
        except BaseException as exc:
            final_error = exc
            report.update(status="FAIL", source_unchanged=False,
                source_after_error={"type": type(exc).__name__, "message": str(exc)})
            if failure is None:
                report["error"] = report["source_after_error"]
        save(output / "report.json", policy.canonical(report))
        if final_error is not None and failure is None:
            raise final_error
    print(json.dumps(result, sort_keys=True), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-manifest", type=Path, required=True)
    parser.add_argument("--module-manifest-sha256", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-count-contract", default=policy.SOURCE_COUNT_V1,
        choices=(policy.SOURCE_COUNT_V1, policy.SOURCE_COUNT_V2, policy.SOURCE_COUNT_V3),
        help="explicit retained v1/v2 or complete-capture v3 source-count contract")
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--source-map-sha256")
    args = parser.parse_args()
    args.module_manifest = args.module_manifest.resolve(strict=True)
    args.output = args.output.absolute()
    if args.child:
        child(args)
    else:
        build(args)
