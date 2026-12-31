"""Compile the complete HIA Core owner with the actual admitted M3 compiler.

This independent development composition does not reuse a cold-origin Core
receipt. The compiler child retains wall20/CPU10/256MiB/8MiB/cleanup3.
The fixed one-call interruption and fresh recovery each keep original buffers.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import resource
import signal
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_capacity_v97_generation_core_producer as policy
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import run as generation
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import build_installation as installation
from experiments.hia_compiler_modules_v9_worker.capacity_v97 import build as original
require, wire, digest, save = policy.require, policy.wire, policy.digest, generation.save
LIMIT, CLEAN_ENV = policy.LIMIT, generation.CLEAN_ENV


def validate_arguments(args):
    require(generation.valid_digest(args.expected_head, 40) and
            generation.valid_digest(args.module_manifest_sha256, 64),
            "exact frozen expected-head and actual M3 manifest pin required")
    root, output = generation.validate_external_paths(ROOT, args.output)
    manifest = args.module_manifest
    require(root == ROOT and isinstance(manifest, Path) and manifest.is_absolute() and
            manifest.resolve(strict=True) == manifest and ROOT not in manifest.parents,
            "original canonical external M3 installation required")
    require(output != manifest.parent and output not in manifest.parents and manifest.parent not in output.parents,
            "new Core output must be separate from the original M3 installation")
    return manifest, output


def original_m3(selected, captures, owner_selection, observer, transport):
    """Reconcile original 175/16 backings; retained copies are not new custody."""
    source = policy.generation.canonical_external_directory(selected.value["generation_root"])
    files = installation.gather_generation(source, selected.generation["inputs_sha256"],
                                           selected.generation["result_sha256"], captures)
    require(policy.generation.validate_generation(files, selected.baseline, source,
            policy.decode(policy.generation.capture_sources()[0])["files"]) == selected.generation,
            "original complete M3 lineage changed")
    count = installation.physically_reconcile(source, files, owner_selection, observer, transport)
    folder = selected.base_path.parent
    native = policy.decode(captures.take(folder / "installation-native.json"))
    request = policy.decode(captures.take(folder / "installation-process-request.json"))
    actual = policy.generation.canonical_external_directory(request["cwd"])
    require(len(native["observations"]) == 16, "original separate 16-call M3 installation required")
    original.reconcile_calls(actual, native["observations"], owner_selection)
    original.reconcile_installation(actual, native, owner_selection)
    for name in policy.generation.INSTALL_IMAGES:
        require(captures.take(actual / name) == captures.take(folder / name),
                "original M3 installation product differs from its retained published bytes")
    return count, len(native["observations"])


def child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(folder == args.output and folder.name == "native" and Path.cwd() == folder and ROOT not in folder.parents,
            "fresh external owned Core compiler working directory required")
    owner_selection, _observer, transport = original.imports(ROOT, folder)
    captures = generation.Captures(owner_selection)
    request_raw = captures.take(folder / "request.json", args.request_sha256, 65536)
    request = policy.decode(request_raw)
    require(type(request) is dict and set(request) == {"schema", "root", "checkout", "source_map_sha256",
            "module_manifest", "module_manifest_pin", "generation", "m3_candidate_pins", "core_source_pin",
            "controlled_interrupt"} and request["schema"] == policy.REQUEST_SCHEMA and request["root"] == str(ROOT) and
            type(request["controlled_interrupt"]) is bool,
            "closed original M3 Core compiler request required")
    policy.generation.require_checkout(request["checkout"])
    source_raw, source_captures = policy.capture_sources()
    require(source_raw == captures.take(folder.parent / "source-before.json", request["source_map_sha256"], LIMIT),
            "actual M3 Core child source closure differs")
    manifest = Path(request["module_manifest"])
    selected_pin = request["module_manifest_pin"]
    captures.take(manifest, selected_pin, policy.module.MANIFEST_LIMIT)
    selected = policy.generation.ModuleV9GenerationSelection(manifest, selected_pin["sha256"])
    source_item = policy.check_original(ROOT / policy.CORE_SOURCE, request["core_source_pin"], policy.module.SOURCE_FILE_LIMIT)
    require(policy.same(request, policy.request_value(selected, manifest, selected_pin, source_raw,
            request["core_source_pin"], interrupted=request["controlled_interrupt"])),
            "Core child must consume its original M3 generation and source")
    products, _pins, candidate_captures = policy.selected_m3_products(selected, physical=True)
    objects = tuple(products[f"module-{index:03d}.o"] for index in range(4))
    image, _descriptor, entry = transport.unpack_linked(products["compiled.linked"], objects,
                                                        transport.public_entry_symbol("f0"))
    policy.module.check_entry(entry)
    require(image == products["compiled.elf"], "actual M3 loaded image differs from its admitted prefix")
    _unpack, _symbol, Compiler, Image = original.dependencies(folder)
    compiler = Compiler(folder, Image(image, digest(image)), image, entry_offset=entry["callable_offset"])
    source = source_item.raw
    require(digest(source) == policy.CORE_SOURCE_SHA, "complete existing Core owner source required")
    save(folder / "core-admission.input.bin", source)
    started = time.monotonic_ns()
    row, output, workspace = compiler.invoke(policy.CALL_NAME, source, b"\xa5" * LIMIT, bytes(LIMIT))
    finished = time.monotonic_ns()
    installation.observe_native_interval(row, started, finished)
    require(0 < row["core_u32"] <= LIMIT and len(output) == len(workspace) == LIMIT and
            output[row["core_u32"]:] == b"\xa5" * (LIMIT - row["core_u32"]),
            "actual M3 Core compiler return extent or complete tail differs")
    save(folder / "core-admission.image.bin", output[:row["core_u32"]])
    captures.recheck()
    source_item.recheck()
    for item in candidate_captures:
        item.recheck()
    selected.check()
    policy.generation.check_snapshots([(item, policy.module.SOURCE_FILE_LIMIT) for item in source_captures])
    require(policy.capture_sources()[0] == source_raw, "M3 Core source changed after actual compilation")
    policy.generation.require_checkout(request["checkout"])
    native = {"schema": policy.NATIVE_SCHEMA, "stage": "m3-core-admission-compile",
        "request_sha256": args.request_sha256, "module_manifest_pin": selected_pin,
        "generation": selected.generation, "m3_candidate_pins": request["m3_candidate_pins"],
        "core_source_pin": request["core_source_pin"], "entry": entry,
        "compiler_image_sha256": digest(image), "compiler_payload_sha256": digest(products["compiled.linked"]),
        "observations": [row], "completed_native_calls": 1, "source_unchanged": True}
    if request["controlled_interrupt"]:
        save(folder / "interrupted-core.json", wire(native))
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("controlled Core interruption did not terminate")
    save(folder / "native-result.json", wire(native))


def publish(output, files, selected, manifest, module_pin, source_raw):
    staging, published = output / ".installation-files-staging", output / "installation-files"
    require(not staging.exists() and not published.exists() and set(files) == set(policy.FILES),
            "fresh closed Core publication paths and inventory required")
    require(sum(len(raw) for raw in files.values()) <= 8 << 20, "closed Core publication exceeds its bound")
    policy.check_core_build(files, selected, manifest, module_pin, source_raw)
    staging.mkdir(mode=0o700)
    for name in policy.FILES:
        raw = files[name]
        require(0 < len(raw) <= (LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT),
                "retained Core artifact exceeds its original bound")
        save(staging / name, raw)
    value = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.module.TARGET,
        "qualification": "development", "scope": policy.scope(), "checkout": selected.checkout,
        "source_map_sha256": digest(source_raw), "module_manifest": str(manifest), "module_manifest_pin": module_pin,
        "files": {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in files.items()}}
    policy.check_header(value)
    raw = wire(value)
    require(len(raw) <= policy.module.MANIFEST_LIMIT, "M3 Core manifest exceeds its bound")
    save(staging / policy.MANIFEST_NAME, raw)
    for name, expected in files.items():
        require(policy.read_artifact(staging / name).raw == expected, "staged Core artifact bytes changed")
    policy.check_original(manifest, module_pin, policy.module.MANIFEST_LIMIT)
    selected.check()
    require(policy.capture_sources()[0] == source_raw, "M3 Core source changed before atomic publication")
    installation.sync_directory(staging)
    os.rename(staging, published)
    installation.sync_directory(output)
    try:
        admitted = policy.ModuleV9GenerationCoreSelection(published / policy.MANIFEST_NAME, digest(raw))
        return {"manifest": str(published / policy.MANIFEST_NAME), "manifest_sha256": digest(raw),
                "composition": admitted.identity()}
    except BaseException:
        installation.retire_publication(output)
        raise


def build_core(args):
    manifest, output = validate_arguments(args)
    generation.ordinary_git(ROOT)
    checkout = generation.git_identity(ROOT, clean=True, expected_head=args.expected_head)
    selected_original = policy.capture_original(manifest, policy.module.MANIFEST_LIMIT)
    module_pin = policy.original_pin(selected_original)
    require(module_pin["sha256"] == args.module_manifest_sha256, "original M3 manifest differs from operator pin")
    selected = policy.generation.ModuleV9GenerationSelection(manifest, args.module_manifest_sha256)
    require(policy.same(selected.checkout, checkout), "fresh M3 must belong to this exact source root and HEAD")
    protected = (Path(selected.value["generation_root"]), selected.baseline.snapshots[0][0].path.parent)
    require(all(output != item and output not in item.parents and item not in output.parents for item in protected),
            "Core output must not overlap original generation or M0 evidence")
    source_raw, source_captures = policy.capture_sources()
    source_original = policy.capture_original(ROOT / policy.CORE_SOURCE, policy.module.SOURCE_FILE_LIMIT)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    result = {"schema": policy.BUILD_SCHEMA, "status": "HOLD", "head": args.expected_head,
        "original_generation_native_calls_reconciled": 0, "original_installation_native_calls_reconciled": 0,
        "core_native_calls_reconciled": 0, "actual_m3_core_compiler_executed": False,
        "manifest_published": False, "controlled_interrupt_requested": args.interrupt_after_native,
        "full_cold_qualification_inherited": False, "worker_complete_compiler_object_executions": 0}
    try:
        save(output / "source-before.json", source_raw)
        owner_selection, observer, transport = original.imports(ROOT, output)
        captures = generation.Captures(owner_selection)
        counts = original_m3(selected, captures, owner_selection, observer, transport)
        result["original_generation_native_calls_reconciled"], result["original_installation_native_calls_reconciled"] = counts
        selected_original.recheck()
        source_original.recheck()
        native_folder = output / "native"
        native_folder.mkdir(mode=0o700)
        request = policy.request_value(selected, manifest, module_pin, source_raw, policy.original_pin(source_original),
                                       interrupted=args.interrupt_after_native)
        request_raw = wire(request)
        save(native_folder / "request.json", request_raw)
        from tools.hia_selfhost_process_owner import run_owned
        owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
            "--output", str(native_folder), "--child", "--request-sha256", digest(request_raw)],
            cwd=native_folder, env=CLEAN_ENV, stdout_path=native_folder / "child.stdout.raw",
            stderr_path=native_folder / "child.stderr.raw", receipt_path=native_folder / "owner.json",
            qualification_seconds=20, cleanup_seconds=3)
        result["owner"] = owner
        owner_raw = captures.take(native_folder / "owner.json", maximum=LIMIT)
        process_raw = captures.take(native_folder / "owner.json.request.json", maximum=LIMIT)
        process_request = policy.generation.validate_native_owner(owner, owner_raw, process_raw,
                                                                 interrupted=args.interrupt_after_native)
        native_name = "interrupted-core.json" if args.interrupt_after_native else "native-result.json"
        native_raw = captures.take(native_folder / native_name, maximum=LIMIT)
        native = policy.decode(native_raw)
        files = {"core-source-map.json": source_raw, "core-request.json": request_raw,
            "core-native.json": native_raw, "core-owner.json": owner_raw, "core-process-request.json": process_raw}
        for name in ("core-admission.input.bin", "core-admission.image.bin", *policy.STORAGE_FILES):
            files[name] = captures.take(native_folder / name, maximum=LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT)
        policy.check_native(native, request, request_raw, process_request, files)
        original.reconcile_calls(native_folder, native["observations"], owner_selection)
        result.update(core_native_calls_reconciled=1, actual_m3_core_compiler_executed=True)
        counts = original_m3(selected, captures, owner_selection, observer, transport)
        result["original_generation_native_calls_reconciled"], result["original_installation_native_calls_reconciled"] = counts
        captures.recheck()
        selected_original.recheck()
        source_original.recheck()
        selected.check()
        policy.generation.check_snapshots([(item, policy.module.SOURCE_FILE_LIMIT) for item in source_captures])
        require(policy.capture_sources()[0] == source_raw and
                generation.git_identity(ROOT, clean=True, expected_head=args.expected_head) == checkout,
                "Core build source or original checkout changed before admission")
        save(output / "source-after.json", source_raw)
        original_aliases = {"core-request.json": "request.json", "core-native.json": native_name,
            "core-owner.json": "owner.json", "core-process-request.json": "owner.json.request.json",
            "core-admission.input.bin": "core-admission.input.bin", "core-admission.image.bin": "core-admission.image.bin",
            **{name: name for name in policy.STORAGE_FILES}}
        native_pins = {}
        for name, actual_name in original_aliases.items():
            item = policy.capture_original(native_folder / actual_name,
                LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT)
            require(item.raw == files[name], "original Core publication capture changed")
            native_pins[name] = policy.original_pin(item)
            item.recheck()
        proof = {"schema": policy.BUILD_SCHEMA,
            "status": "CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED" if args.interrupt_after_native
                      else "CURRENT_M3_NATIVE_CORE_BUILD_PASS",
            "checkout": checkout, "scope": policy.scope(), "source_map_sha256": digest(source_raw),
            "builder_sha256": policy.decode(source_raw)["files"][policy.BUILDER]["sha256"],
            "module_manifest_pin": module_pin, "generation": selected.generation,
            "request_sha256": digest(request_raw), "native_sha256": digest(native_raw), "owner": owner,
            "native_artifact_pins": native_pins,
            "original_generation_native_calls_reconciled": counts[0], "original_installation_native_calls_reconciled": counts[1],
            "core_native_calls_reconciled": 1, "original_guarded_storage_reconciled_after_ECHILD": True,
            "source_unchanged": True, "physical_custody_restored_by_publication": False}
        files["core-build.json"] = wire(proof)
        files["core-admission.manifest.json"] = wire({"schema": policy.core.SCHEMA,
            "source_sha256": policy.CORE_SOURCE_SHA, "image_path": "core-admission.image.bin",
            "image_sha256": digest(files["core-admission.image.bin"]),
            "compiler_sha256": native["compiler_image_sha256"]})
        files["core-helpers.json"] = wire(policy.helper_value(digest(files["core-admission.manifest.json"])))
        policy.check_core_build(files, selected, manifest, module_pin, source_raw, interrupted=args.interrupt_after_native)
        save(output / "core-build.json", files["core-build.json"])
        if args.interrupt_after_native:
            require(not (native_folder / "native-result.json").exists() and
                    not (output / "installation-files").exists() and not (output / ".installation-files-staging").exists(),
                    "interrupted Core compilation may not expose a selectable manifest")
            result.update(reason="CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED",
                          original_guarded_storage_reconciled_after_ECHILD=True)
            save(output / "installation-result.json", wire(result))
            print(json.dumps(result, sort_keys=True), flush=True)
            return 1
        published = publish(output, files, selected, manifest, module_pin, source_raw)
        captures.recheck()
        selected_original.recheck()
        source_original.recheck()
        require(policy.capture_sources()[0] == source_raw, "Core source changed after publication")
        result.update(status="CURRENT_M3_NATIVE_CORE_COMPOSITION_PUBLISHED", manifest_published=True,
                      original_guarded_storage_reconciled_after_ECHILD=True, **published)
        save(output / "installation-result.json", wire(result))
        print(json.dumps(result, sort_keys=True), flush=True)
        return 0
    except BaseException as error:
        installation.retire_publication(output)
        result.update(status="HOLD", manifest_published=False, error=type(error).__name__ + ": " + str(error))
        if not (output / "installation-result.json").exists():
            save(output / "installation-result.json", wire(result))
        print(json.dumps(result, sort_keys=True), flush=True)
        return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-manifest", type=Path)
    parser.add_argument("--module-manifest-sha256")
    parser.add_argument("--expected-head")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--interrupt-after-native", action="store_true")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--request-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ),
            "ambient compiler/runtime selectors refused")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            "explicit isolated no-site no-bytecode Python required")
    require(ROOT == policy.ROOT == original.ROOT == generation.EXPERIMENT_ROOT,
            "M3 selector, Core builder, original owners and generation driver must share one source root")
    if args.child:
        require(generation.valid_digest(args.request_sha256, 64), "exact native Core request pin required")
        child(args)
        return 0
    return build_core(args)


if __name__ == "__main__":
    raise SystemExit(main())
