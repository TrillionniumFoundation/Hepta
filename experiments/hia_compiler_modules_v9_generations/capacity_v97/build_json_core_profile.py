"""Build two private JSON owners with the actual installed M3 compiler.

The original M3 and M3 Core installations remain independent inputs. Native
construction keeps wall20/CPU10/256MiB/8MiB/cleanup3 and complete guarded files.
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
from hepta import hia_module_compiler_v9_capacity_v97_generation_json_producer as policy
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import run as generation
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import build_installation as installation
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import build_core_profile as core_builder
from experiments.hia_compiler_modules_v9_worker.capacity_v97 import build as original
require, wire, digest, save = policy.require, policy.wire, policy.digest, generation.save
LIMIT, CLEAN_ENV = policy.LIMIT, generation.CLEAN_ENV


def validate_arguments(args):
    require(generation.valid_digest(args.expected_head, 40)
        and generation.valid_digest(args.core_manifest_sha256, 64), "exact frozen HEAD and original M3 Core pin required")
    root, output = generation.validate_external_paths(ROOT, args.output)
    manifest = args.core_manifest
    require(root == ROOT and isinstance(manifest, Path) and manifest.is_absolute()
        and manifest.resolve(strict=True) == manifest and ROOT not in manifest.parents,
        "original canonical external M3 Core installation required")
    require(output != manifest.parent and output not in manifest.parents and manifest.parent not in output.parents,
            "private JSON output must be separate from its original Core installation")
    return manifest, output


def reconcile_originals(selected, captures, owner_selection, observer, transport):
    counts = core_builder.original_m3(selected.module_selection, captures, owner_selection, observer, transport)
    selected.check()
    native = policy.decode(captures.take(selected.root / "core-native.json"))
    request = policy.decode(captures.take(selected.root / "core-process-request.json"))
    actual = policy.generation.canonical_external_directory(request["cwd"])
    require(len(native["observations"]) == 1, "one original M3-produced Core compilation required")
    original.reconcile_calls(actual, native["observations"], owner_selection)
    selected.check()
    return (*counts, 1)


def child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(folder == args.output and folder.name == "native" and Path.cwd() == folder and ROOT not in folder.parents,
            "fresh external owned JSON compiler working directory required")
    owner_selection, _observer, transport = original.imports(ROOT, folder)
    captures = generation.Captures(owner_selection)
    request_raw = captures.take(folder / "request.json", args.request_sha256, 65536)
    request = policy.decode(request_raw)
    require(type(request) is dict and set(request) == {"schema", "root", "checkout", "source_map_sha256",
        "core_manifest", "core_manifest_pin", "generation", "m3_candidate_pins", "json_source_pins", "controlled_interrupt"}
        and request["schema"] == policy.REQUEST_SCHEMA and request["root"] == str(ROOT)
        and type(request["controlled_interrupt"]) is bool
        and type(request["json_source_pins"]) is dict and set(request["json_source_pins"]) == set(policy.ROLES),
        "closed original private JSON compiler request required")
    policy.generation.require_checkout(request["checkout"])
    source_raw, source_captures = policy.capture_sources()
    require(source_raw == captures.take(folder.parent / "source-before.json", request["source_map_sha256"], LIMIT),
            "actual private JSON child source closure differs")
    manifest, pin = Path(request["core_manifest"]), request["core_manifest_pin"]
    captures.take(manifest, pin, policy.module.MANIFEST_LIMIT)
    selected = policy.core_install.ModuleV9GenerationCoreSelection(manifest, pin["sha256"])
    source_items = {role: policy.check_original(ROOT / spec[1], request["json_source_pins"][role], policy.module.SOURCE_FILE_LIMIT)
                    for role, spec in policy.ROLES.items()}
    require(policy.same(request, policy.request_value(selected, manifest, pin, source_raw,
        request["json_source_pins"], interrupted=request["controlled_interrupt"])),
        "JSON child must consume original M3/Core lineage and both original sources")
    products, _pins, originals = policy.core_install.selected_m3_products(selected.module_selection, physical=True)
    objects = tuple(products[f"module-{index:03d}.o"] for index in range(4))
    image, _descriptor, entry = transport.unpack_linked(products["compiled.linked"], objects, transport.public_entry_symbol("f0"))
    policy.module.check_entry(entry)
    require(image == products["compiled.elf"], "actual M3 loaded image differs from its admitted prefix")
    _unpack, _symbol, Compiler, Image = original.dependencies(folder)
    compiler = Compiler(folder, Image(image, digest(image)), image, entry_offset=entry["callable_offset"])
    observations = []
    for role, (prefix, source_path, _schema) in policy.ROLES.items():
        source = source_items[role].raw
        require(digest(source) == policy.decode(source_raw)["files"][source_path]["sha256"], "original declared JSON source required")
        save(folder / (prefix + ".input.bin"), source)
        started = time.monotonic_ns()
        row, output, workspace = compiler.invoke(policy.CALLS[role], source, b"\xa5" * LIMIT, bytes(LIMIT))
        finished = time.monotonic_ns()
        installation.observe_native_interval(row, started, finished)
        observations.append(row)
        # Keep a completed prefix even if a later call or source check fails.
        # This alone is not admission or reconciliation of a failed owner.
        save(folder / (prefix + ".call-observation.json"), wire(row))
        require(0 < row["core_u32"] <= LIMIT and len(output) == len(workspace) == LIMIT
            and output[row["core_u32"]:] == b"\xa5" * (LIMIT - row["core_u32"]),
            "actual M3 JSON compiler extent or complete tail differs")
        save(folder / (prefix + ".image.bin"), output[:row["core_u32"]])
    captures.recheck()
    for item in (*source_items.values(), *originals):
        item.recheck()
    selected.check()
    policy.generation.check_snapshots([(item, policy.module.SOURCE_FILE_LIMIT) for item in source_captures])
    require(policy.capture_sources()[0] == source_raw, "JSON source changed after actual M3 compilation")
    policy.generation.require_checkout(request["checkout"])
    native = {"schema": policy.NATIVE_SCHEMA, "stage": "m3-json-owners-compile", "request_sha256": args.request_sha256,
        "core_manifest_pin": pin, "generation": selected.module_selection.generation,
        "m3_candidate_pins": request["m3_candidate_pins"], "json_source_pins": request["json_source_pins"], "entry": entry,
        "compiler_image_sha256": digest(image), "compiler_payload_sha256": digest(products["compiled.linked"]),
        "observations": observations, "completed_native_calls": 2, "source_unchanged": True}
    if request["controlled_interrupt"]:
        save(folder / "interrupted-json.json", wire(native))
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("controlled JSON construction interruption did not terminate")
    save(folder / "native-result.json", wire(native))


def publish(output, files, selected, manifest, pin, source_raw):
    staging, published = output / ".installation-files-staging", output / "installation-files"
    require(not staging.exists() and not published.exists() and set(files) == set(policy.FILES),
            "fresh closed private JSON publication paths and inventory required")
    require(sum(map(len, files.values())) <= 8 << 20, "private JSON publication exceeds its fixed bound")
    policy.check_build(files, selected, manifest, pin, source_raw)
    staging.mkdir(mode=0o700)
    for name in policy.FILES:
        maximum = LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT
        require(0 < len(files[name]) <= maximum, "retained JSON artifact exceeds its bound")
        save(staging / name, files[name])
    value = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.module.TARGET,
        "qualification": "development", "scope": policy.scope(), "checkout": selected.module_selection.checkout,
        "source_map_sha256": digest(source_raw), "core_manifest": str(manifest), "core_manifest_pin": pin,
        "files": {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in files.items()}}
    raw = wire(value)
    require(len(raw) <= policy.module.MANIFEST_LIMIT, "private JSON manifest exceeds its bound")
    save(staging / policy.MANIFEST_NAME, raw)
    for name, expected in files.items():
        maximum = LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT
        require(policy.module._read(staging / name, maximum).raw == expected, "staged JSON bytes changed")
    policy.check_original(manifest, pin, policy.module.MANIFEST_LIMIT)
    selected.check()
    require(policy.capture_sources()[0] == source_raw, "JSON source changed before atomic publication")
    installation.sync_directory(staging)
    os.rename(staging, published)
    installation.sync_directory(output)
    try:
        admitted = policy.ModuleV9GenerationJsonSelection(published / policy.MANIFEST_NAME, digest(raw))
        return {"manifest": str(published / policy.MANIFEST_NAME), "manifest_sha256": digest(raw), "composition": admitted.identity()}
    except BaseException:
        installation.retire_publication(output)
        raise


def build(args):
    manifest, output = validate_arguments(args)
    generation.ordinary_git(ROOT)
    checkout = generation.git_identity(ROOT, clean=True, expected_head=args.expected_head)
    selected_original = policy.capture_original(manifest, policy.module.MANIFEST_LIMIT)
    pin = policy.original_pin(selected_original)
    require(pin["sha256"] == args.core_manifest_sha256, "original M3 Core manifest differs from operator pin")
    selected = policy.core_install.ModuleV9GenerationCoreSelection(manifest, pin["sha256"])
    require(policy.same(selected.module_selection.checkout, checkout), "fresh M3 Core must belong to this exact source root and HEAD")
    m3 = selected.module_selection
    protected = (Path(m3.value["generation_root"]), m3.baseline.snapshots[0][0].path.parent,
                 m3.base_path.parent, selected.root)
    require(all(output != item and output not in item.parents and item not in output.parents for item in protected),
            "JSON output cannot overlap original M0/generation/M3/Core evidence")
    source_raw, source_captures = policy.capture_sources()
    sources = {role: policy.capture_original(ROOT / spec[1], policy.module.SOURCE_FILE_LIMIT) for role, spec in policy.ROLES.items()}
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    result = {"schema": policy.BUILD_SCHEMA, "status": "HOLD", "head": args.expected_head,
        "original_generation_native_calls_reconciled": 0, "original_installation_native_calls_reconciled": 0,
        "original_core_native_calls_reconciled": 0, "json_native_calls_reconciled": 0,
        "actual_m3_json_compiler_executed": None, "manifest_published": False,
        "controlled_interrupt_requested": args.interrupt_after_native, "full_cold_qualification_inherited": False,
        "worker_complete_compiler_object_executions": 0}
    try:
        save(output / "source-before.json", source_raw)
        owner_selection, observer, transport = original.imports(ROOT, output)
        captures = generation.Captures(owner_selection)
        counts = reconcile_originals(selected, captures, owner_selection, observer, transport)
        for name, value in zip(("original_generation_native_calls_reconciled", "original_installation_native_calls_reconciled",
                               "original_core_native_calls_reconciled"), counts, strict=True):
            result[name] = value
        selected_original.recheck()
        for source in sources.values():
            source.recheck()
        native_folder = output / "native"
        native_folder.mkdir(mode=0o700)
        request = policy.request_value(selected, manifest, pin, source_raw,
            {role: policy.original_pin(item) for role, item in sources.items()}, interrupted=args.interrupt_after_native)
        request_raw = wire(request)
        save(native_folder / "request.json", request_raw)
        from tools.hia_selfhost_process_owner import run_owned
        owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--output", str(native_folder),
            "--child", "--request-sha256", digest(request_raw)], cwd=native_folder, env=CLEAN_ENV,
            stdout_path=native_folder / "child.stdout.raw", stderr_path=native_folder / "child.stderr.raw",
            receipt_path=native_folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
        result["owner"] = owner
        owner_raw = captures.take(native_folder / "owner.json", maximum=LIMIT)
        process_raw = captures.take(native_folder / "owner.json.request.json", maximum=LIMIT)
        process = policy.generation.validate_native_owner(owner, owner_raw, process_raw, interrupted=args.interrupt_after_native)
        native_name = "interrupted-json.json" if args.interrupt_after_native else "native-result.json"
        native_raw = captures.take(native_folder / native_name, maximum=LIMIT)
        native = policy.decode(native_raw)
        files = {"json-source-map.json": source_raw, "json-request.json": request_raw,
            "json-native.json": native_raw, "json-owner.json": owner_raw, "json-process-request.json": process_raw}
        products = [prefix + suffix for prefix, _source, _schema in policy.ROLES.values() for suffix in (".input.bin", ".image.bin")]
        for name in (*products, *policy.STORAGE_FILES):
            files[name] = captures.take(native_folder / name, maximum=LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT)
        policy.check_native(native, request, request_raw, process, files, policy.decode(source_raw)["files"])
        original.reconcile_calls(native_folder, native["observations"], owner_selection)
        result.update(json_native_calls_reconciled=2, actual_m3_json_compiler_executed=True)
        counts = reconcile_originals(selected, captures, owner_selection, observer, transport)
        captures.recheck()
        selected_original.recheck()
        for source in sources.values():
            source.recheck()
        selected.check()
        policy.generation.check_snapshots([(item, policy.module.SOURCE_FILE_LIMIT) for item in source_captures])
        require(policy.capture_sources()[0] == source_raw and generation.git_identity(ROOT, clean=True, expected_head=args.expected_head) == checkout,
                "private JSON source/checkout changed before admission")
        save(output / "source-after.json", source_raw)
        aliases = {"json-request.json": "request.json", "json-native.json": native_name,
            "json-owner.json": "owner.json", "json-process-request.json": "owner.json.request.json",
            **{name: name for name in (*products, *policy.STORAGE_FILES)}}
        pins = {}
        for name, actual_name in aliases.items():
            item = policy.capture_original(native_folder / actual_name, LIMIT + 32 if name in policy.STORAGE_FILES else LIMIT)
            require(item.raw == files[name], "original private JSON publication capture changed")
            pins[name] = policy.original_pin(item)
            item.recheck()
        proof = {"schema": policy.BUILD_SCHEMA,
            "status": "CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED" if args.interrupt_after_native else "CURRENT_M3_NATIVE_JSON_BUILD_PASS",
            "checkout": checkout, "scope": policy.scope(), "source_map_sha256": digest(source_raw),
            "builder_sha256": policy.decode(source_raw)["files"][policy.BUILDER]["sha256"],
            "core_manifest_pin": pin, "generation": selected.module_selection.generation,
            "request_sha256": digest(request_raw), "native_sha256": digest(native_raw), "owner": owner, "native_artifact_pins": pins,
            "original_generation_native_calls_reconciled": counts[0], "original_installation_native_calls_reconciled": counts[1],
            "original_core_native_calls_reconciled": counts[2], "json_native_calls_reconciled": 2,
            "original_guarded_storage_reconciled_after_ECHILD": True, "source_unchanged": True,
            "physical_custody_restored_by_publication": False}
        files["json-build.json"] = wire(proof)
        manifests = {}
        for role, (prefix, source_path, schema) in policy.ROLES.items():
            raw = wire({"schema": schema, "source_sha256": digest(sources[role].raw), "image_path": prefix + ".image.bin",
                "image_sha256": digest(files[prefix + ".image.bin"]), "compiler_sha256": native["compiler_image_sha256"]})
            files[prefix + ".manifest.json"] = manifests[role] = raw
        files["private-json-owners.json"] = wire(policy.descriptor(selected, manifests))
        policy.check_build(files, selected, manifest, pin, source_raw, interrupted=args.interrupt_after_native)
        save(output / "json-build.json", files["json-build.json"])
        if args.interrupt_after_native:
            require(not (native_folder / "native-result.json").exists() and not (output / "installation-files").exists()
                and not (output / ".installation-files-staging").exists(), "interrupted JSON compilation cannot expose a selectable manifest")
            result.update(reason="CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED", original_guarded_storage_reconciled_after_ECHILD=True)
            save(output / "installation-result.json", wire(result))
            print(json.dumps(result, sort_keys=True), flush=True)
            return 1
        published = publish(output, files, selected, manifest, pin, source_raw)
        captures.recheck()
        selected_original.recheck()
        for source in sources.values():
            source.recheck()
        require(policy.capture_sources()[0] == source_raw, "JSON source changed after publication")
        result.update(status="CURRENT_M3_NATIVE_JSON_CORE_COMPOSITION_PUBLISHED", manifest_published=True,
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
    parser.add_argument("--core-manifest", type=Path)
    parser.add_argument("--core-manifest-sha256")
    parser.add_argument("--expected-head")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--interrupt-after-native", action="store_true")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--request-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ), "ambient compiler/runtime selectors refused")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "explicit isolated no-site no-bytecode Python required")
    require(ROOT == policy.ROOT == original.ROOT == generation.EXPERIMENT_ROOT == core_builder.ROOT,
            "private JSON selector/builder/original owners/generation must share one source root")
    if args.child:
        require(generation.valid_digest(args.request_sha256, 64), "exact private JSON child request pin required")
        child(args)
        return 0
    return build(args)


if __name__ == "__main__":
    raise SystemExit(main())
