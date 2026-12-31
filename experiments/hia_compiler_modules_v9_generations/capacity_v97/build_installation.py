"""Build an explicit development installation from the actual completed M3 product.

The original M0 selector and all 19 generation admissions remain unchanged.
Only this trusted experiment executes its fixed compiler fixtures. Publication
binds original owned backing files after ECHILD, then atomically exposes the
new manifest. The selected worker producer remains object-only.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import resource
import signal
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_capacity_v97_generation_producer as policy
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import run as generation
from experiments.hia_compiler_modules_v9_worker.capacity_v97 import build
require, digest, wire, save = policy.require, policy.digest, policy.wire, generation.save
LIMIT, CLEAN_ENV = policy.LIMIT, generation.CLEAN_ENV


def validate_arguments(args):
    require(generation.valid_digest(args.expected_head, 40), "exact frozen expected-head required")
    require(all(generation.valid_digest(v, 64) for v in (
        args.expected_generation_inputs_sha256, args.expected_generation_result_sha256, args.module_manifest_sha256)),
        "exact original generation and fresh M0 pins required")
    root, output = generation.validate_external_paths(ROOT, args.output)
    require(root == ROOT and args.generation_root is not None and args.module_manifest is not None,
            "original current source and explicit generation/M0 inputs required")
    original = policy.canonical_external_directory(str(args.generation_root))
    manifest = args.module_manifest
    require(manifest.is_absolute() and manifest.resolve(strict=True) == manifest and
            output != original and original not in output.parents and output not in original.parents and
            output != manifest.parent and manifest.parent not in output.parents,
            "fresh output must be outside original generation and M0 installation inputs")
    return original, output


def gather_generation(root, inputs_pin, result_pin, captures):
    files = {}
    for target, source in policy.GENERATION_ROSTER.items():
        limit = 8 << 20 if target == "generation.workspace.json" else LIMIT
        files[target] = captures.take(root / source, maximum=limit)
    require(digest(files["generation.inputs.json"]) == inputs_pin and
            digest(files["generation.result.json"]) == result_pin, "explicit original generation pins differ")
    return files


def physically_reconcile(original, files, owner_selection, observer, transport):
    """Read the original backing files, not their published record copies."""
    from experiments.hia_word64_consumers.word64_products import reconcile_compiled_result
    complete = owner_selection.capture_file(ROOT / "examples/hia_bootstrap/selfhost.hepta", LIMIT).raw
    sample = owner_selection.capture_file(ROOT / "examples/hia_bootstrap/bytesum.hepta", LIMIT).raw
    reference = files["generation.seed.cold-compiler.image.bin"]
    workspace = files["generation.workspace.json"]
    class CurrentSelection:
        capture_file = staticmethod(owner_selection.capture_file)
        ROLES = policy.module.OWNER_ROLES
    count = 0
    for spec in policy.PLAN:
        folder, prefix = original / spec["stage"], "generation." + spec["stage"] + "."
        native = policy.decode(files[prefix + "native.json"])
        admission = policy.decode(files[prefix + "admission.json"])
        for name, pin in admission["artifacts"].items():
            item = owner_selection.capture_file(folder / name, 8 << 20)
            require(generation.file_pin(item) == pin and item.raw == files[prefix + name],
                    "original admitted candidate physical custody differs")
            item.recheck()
        if spec["kind"] == "modules":
            require(observer.reconcile_mutable_files(folder, native, CurrentSelection) == 20 and
                    reconcile_compiled_result(folder, native, CurrentSelection, transport, "f0", workspace) == 10,
                    "actual module inputs/outputs or full original buffers differ")
        else:
            generation.reconcile_pairs(folder, native, spec, build, policy.module, owner_selection,
                                       complete, sample, reference)
        count += len(native["observations"])
    require(count == 175, "all 175 original generation calls must be physically reconciled")
    return count


def observe_native_interval(row, started, finished):
    require(type(row) is dict and "native_started_ns" not in row and "native_finished_ns" not in row and
            type(started) is int and type(finished) is int and started <= finished,
            "fresh actual installation invocation interval required")
    row.update(native_started_ns=started, native_finished_ns=finished)


def child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(folder == args.output and folder.name == "native" and Path.cwd() == folder and ROOT not in folder.parents,
            "fresh external owned native working directory required")
    owner_selection, _observer, transport = build.imports(ROOT, folder)
    cap = generation.Captures(owner_selection)
    request_raw = cap.take(folder / "request.json", args.request_sha256, 65536)
    request = policy.decode(request_raw)
    require(type(request) is dict and set(request) == {"schema", "root", "head", "source_map_sha256",
            "generation_root", "generation_inputs_sha256", "generation_result_sha256", "m3_admission_sha256",
            "module_manifest", "module_manifest_sha256", "controlled_interrupt"} and
            request["schema"] == policy.REQUEST_SCHEMA and request["root"] == str(ROOT) and
            type(request["controlled_interrupt"]) is bool, "closed current M3 installation request required")
    checkout = generation.git_identity(ROOT, clean=True, expected_head=request["head"])
    source_raw, source_captures = policy.capture_sources()
    require(source_raw == cap.take(folder.parent / "source-before.json", request["source_map_sha256"], LIMIT),
            "native installation source closure differs")
    baseline = policy.module.ModuleV9CapacityV97Selection(request["module_manifest"], request["module_manifest_sha256"])
    original = policy.canonical_external_directory(request["generation_root"])
    files = gather_generation(original, request["generation_inputs_sha256"], request["generation_result_sha256"], cap)
    identity = policy.validate_generation(files, baseline, original, policy.decode(source_raw)["files"])
    require(identity["head"] == request["head"] and identity["m3_admission_sha256"] == request["m3_admission_sha256"],
            "native entry must be the admitted M3 candidate")
    for name, pin in policy.decode(files["generation.m3-modules.admission.json"])["artifacts"].items():
        cap.take(original / "m3-modules" / name, pin)
    payload = files["generation.m3-modules.compiled.linked"]
    objects = tuple(files[f"generation.m3-modules.module-{i:03d}.o"] for i in range(4))
    image, _descriptor, entry = transport.unpack_linked(payload, objects, transport.public_entry_symbol("f0"))
    policy.module.check_entry(entry)
    _unpack, _symbol, Compiler, Image = build.dependencies(folder)
    reference = files["generation.seed.cold-compiler.image.bin"]
    linked = Compiler(folder, Image(image, digest(image)), image, entry_offset=entry["callable_offset"])
    classic = Compiler(folder, Image(reference, digest(reference)), reference)
    result, observations = build.install_native(folder, linked, classic, image, entry, cap.take,
                                                 observe=observe_native_interval)
    require(len(observations) == 16, "exact original installation call count required")
    cap.recheck()
    baseline.check()
    policy.check_snapshots([(item, policy.module.SOURCE_FILE_LIMIT) for item in source_captures])
    require(policy.capture_sources()[0] == source_raw and
            generation.git_identity(ROOT, clean=True, expected_head=request["head"]) == checkout,
            "native source or original checkout changed")
    native = {"schema": policy.NATIVE_SCHEMA, "stage": "generation-installation", "request_sha256": args.request_sha256,
        "result": result, "observations": observations, "completed_native_calls": 16, "source_unchanged": True}
    if request["controlled_interrupt"]:
        save(folder / "interrupted-installation.json", wire(native))
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("controlled installation interruption did not terminate")
    save(folder / "native-result.json", wire(native))


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def retire_publication(output):
    published = output / "installation-files"
    if published.exists():
        rejected = output / ".installation-files-rejected"
        require(not rejected.exists(), "failed publication retirement path already exists")
        os.rename(published, rejected)
        sync_directory(output)


def publish(output, files, baseline, identity, original, source_raw, checkout):
    require(set(files) == set(policy.FILES), "closed original and new installation file inventory required")
    staging, published = output / ".installation-files-staging", output / "installation-files"
    require(not staging.exists() and not published.exists(), "fresh private publication paths required")
    require(sum(len(raw) for raw in files.values()) <= 32 << 20, "closed publication exceeds its bound")
    staging.mkdir(mode=0o700)
    for name, raw in files.items():
        require(len(raw) <= (8 << 20 if name == "generation.workspace.json" else LIMIT),
                "retained generation artifact exceeds its original bound")
        save(staging / name, raw)
    (staging / "hia-core-json").chmod(0o700)
    source_map = policy.decode(source_raw)["files"]
    legacy = policy.manifest_value(staging / "hia-core-json",
        compiler_sha256=digest(files["adapted-compiler.image.bin"]),
        frontend_sha256=digest(files["frontend.image.bin"]), packer_sha256=digest(files["cli-packer.image.bin"]),
        cold_report_sha256=None, source_sha256={name: source_map[name]["sha256"] for name in policy.module.LEGACY_SOURCES})
    legacy_raw = wire(legacy)
    save(staging / "compiler-manifest.json", legacy_raw)
    base_selection = policy._Selection(staging / "compiler-manifest.json", digest(legacy_raw))
    policy.check_legacy(base_selection.value, files)
    require(policy.validate_generation(files, baseline, original, source_map) == identity,
            "generation identity changed before atomic publication")
    policy.validate_installation(files, baseline, identity, original, source_raw)
    value = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.module.TARGET,
        "qualification": "development", "scope": policy.scope(), "source_map_sha256": digest(source_raw),
        "baseline_module_manifest": str(baseline.snapshots[0][0].path),
        "baseline_module_manifest_sha256": baseline.sha256, "generation_root": str(original),
        "generation_inputs_sha256": identity["inputs_sha256"], "generation_result_sha256": identity["result_sha256"],
        "compiler_manifest_sha256": digest(legacy_raw),
        "files": {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in files.items()}}
    raw = wire(value)
    require(len(raw) <= policy.module.MANIFEST_LIMIT, "generation manifest exceeds its bound")
    save(staging / policy.MANIFEST_NAME, raw)
    for name, expected in files.items():
        require(policy.module._read(staging / name, max(1, len(expected))).raw == expected,
                "staged publication bytes differ")
    base_selection.check()
    baseline.check()
    require(policy.capture_sources()[0] == source_raw, "source changed before atomic publication")
    policy.require_checkout(checkout)
    sync_directory(staging)
    os.rename(staging, published)
    sync_directory(output)
    try:
        selected = policy.ModuleV9GenerationSelection(published / policy.MANIFEST_NAME, digest(raw))
        return {"manifest": str(published / policy.MANIFEST_NAME), "manifest_sha256": digest(raw),
                "producer": selected.identity()}
    except BaseException:
        retire_publication(output)
        raise


def build_installation(args):
    original, output = validate_arguments(args)
    generation.ordinary_git(ROOT)
    checkout = generation.git_identity(ROOT, clean=True, expected_head=args.expected_head)
    baseline = policy.module.ModuleV9CapacityV97Selection(args.module_manifest, args.module_manifest_sha256)
    require(baseline.proof["head"] == args.expected_head, "fresh M0 belongs to another frozen source HEAD")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    result = {"schema": policy.BUILD_SCHEMA, "status": "HOLD", "head": args.expected_head,
        "original_generation_native_calls_reconciled": 0, "installation_native_calls_reconciled": 0,
        "manifest_published": False, "controlled_interrupt_requested": args.interrupt_after_native,
        "full_cold_qualification_inherited": False, "worker_complete_compiler_object_executions": 0}
    try:
        owner_selection, observer, transport = build.imports(ROOT, output)
        captures = generation.Captures(owner_selection)
        source_raw, source_captures = policy.capture_sources()
        save(output / "source-before.json", source_raw)
        files = gather_generation(original, args.expected_generation_inputs_sha256,
                                  args.expected_generation_result_sha256, captures)
        identity = policy.validate_generation(files, baseline, original, policy.decode(source_raw)["files"])
        require(identity["head"] == args.expected_head, "explicit generation HEAD differs")
        result["original_generation_native_calls_reconciled"] = physically_reconcile(
            original, files, owner_selection, observer, transport)
        captures.recheck()
        native_folder = output / "native"
        native_folder.mkdir(mode=0o700)
        request = {"schema": policy.REQUEST_SCHEMA, "root": str(ROOT), "head": args.expected_head,
            "source_map_sha256": digest(source_raw), "generation_root": str(original),
            "generation_inputs_sha256": identity["inputs_sha256"], "generation_result_sha256": identity["result_sha256"],
            "m3_admission_sha256": identity["m3_admission_sha256"], "module_manifest": str(args.module_manifest),
            "module_manifest_sha256": args.module_manifest_sha256, "controlled_interrupt": args.interrupt_after_native}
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
        process_request_raw = captures.take(native_folder / "owner.json.request.json", maximum=LIMIT)
        policy.validate_native_owner(owner, owner_raw, process_request_raw, interrupted=args.interrupt_after_native)
        native_name = "interrupted-installation.json" if args.interrupt_after_native else "native-result.json"
        native_raw = captures.take(native_folder / native_name, maximum=LIMIT)
        native = policy.decode(native_raw)
        require(native.get("schema") == policy.NATIVE_SCHEMA and native.get("stage") == "generation-installation" and
                native.get("request_sha256") == digest(request_raw) and native.get("source_unchanged") is True and
                type(native.get("completed_native_calls")) is int and native["completed_native_calls"] == 16 and
                type(native.get("observations")) is list and len(native["observations"]) == 16,
                "complete actual installation record required")
        build.reconcile_calls(native_folder, native["observations"], owner_selection)
        build.reconcile_installation(native_folder, native, owner_selection)
        for name in policy.INSTALL_IMAGES:
            files[name] = captures.take(native_folder / name, maximum=LIMIT)
        check_files = {name: files[name] for name in policy.INSTALL_IMAGES}
        check_files["compiled.linked"] = files["generation.m3-modules.compiled.linked"]
        policy.module.check_installation_products(check_files, native, policy.decode(source_raw)["files"])
        result["installation_native_calls_reconciled"] = 16
        result["original_generation_native_calls_reconciled"] = physically_reconcile(
            original, files, owner_selection, observer, transport)
        captures.recheck()
        baseline.check()
        policy.check_snapshots([(item, policy.module.SOURCE_FILE_LIMIT) for item in source_captures])
        require(policy.capture_sources()[0] == source_raw and
                generation.git_identity(ROOT, clean=True, expected_head=args.expected_head) == checkout,
                "source or HEAD changed before admission")
        save(output / "source-after.json", source_raw)
        if args.interrupt_after_native:
            require(not (native_folder / "native-result.json").exists() and
                    not (output / "installation-files").exists(),
                    "interrupted installation may not expose a selectable manifest")
            result.update(reason="CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED",
                          original_guarded_storage_reconciled_after_ECHILD=True)
            save(output / "installation-result.json", wire(result))
            print(json.dumps(result, sort_keys=True), flush=True)
            return 1
        proof = {"schema": policy.BUILD_SCHEMA, "status": "CURRENT_V9_GENERATION_INSTALLATION_PASS",
            "head": args.expected_head, "source_map_sha256": digest(source_raw),
            "builder_sha256": policy.decode(source_raw)["files"][policy.SOURCE_EXTRA[1]]["sha256"],
            "generation": identity, "baseline_manifest_sha256": baseline.sha256,
            "installation_request_sha256": digest(request_raw), "installation_native_sha256": digest(native_raw),
            "owner": owner, "original_guarded_storage_reconciled_after_ECHILD": True,
            "source_unchanged": True, "physical_custody_restored_by_publication": False}
        files.update({"source-map.json": source_raw, "installation-build.json": wire(proof),
            "installation-request.json": request_raw, "installation-native.json": native_raw,
            "installation-owner.json": owner_raw, "installation-process-request.json": process_request_raw})
        policy.validate_installation(files, baseline, identity, original, source_raw)
        published = publish(output, files, baseline, identity, original, source_raw, checkout)
        result.update(status="CURRENT_V9_GENERATION_INSTALLATION_PUBLISHED", manifest_published=True,
                      original_guarded_storage_reconciled_after_ECHILD=True, **published)
        save(output / "installation-result.json", wire(result))
        print(json.dumps(result, sort_keys=True), flush=True)
        return 0
    except BaseException as error:
        retire_publication(output)
        result.update(status="HOLD", manifest_published=False, error=type(error).__name__ + ": " + str(error))
        if not (output / "installation-result.json").exists():
            save(output / "installation-result.json", wire(result))
        print(json.dumps(result, sort_keys=True), flush=True)
        return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation-root", type=Path)
    parser.add_argument("--expected-generation-inputs-sha256")
    parser.add_argument("--expected-generation-result-sha256")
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
    require(ROOT == policy.ROOT == build.ROOT == generation.EXPERIMENT_ROOT,
            "selector, builder, generation driver and M0 must share their original source root")
    if args.child:
        require(generation.valid_digest(args.request_sha256, 64), "exact native installation request pin required")
        child(args)
        return 0
    return build_installation(args)


if __name__ == "__main__":
    raise SystemExit(main())
