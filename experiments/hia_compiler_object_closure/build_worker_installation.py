"""Install an explicitly selected compiler derived from the complete Worker object.

All executable bytes are emitted by the original HIA packer under the existing
owned native process. Publication exposes its manifest only after full retained
output reconciliation and source checks. The public object loader is unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import resource
import signal
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta import hia_object_compiler_producer as policy
from hepta import hia_module_compiler_v9_producer as module
from experiments.hia_compiler_modules_v9_generations import run as generation

LIMIT = module.LIMIT
require, digest, wire = policy.require, policy.digest, policy.wire
save = generation.save


def child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(Path.cwd() == folder, "original owned native directory required")
    _build, _module, custody, _observer, _transport, Image, Compiler = generation.bootstrap(ROOT, folder)
    captures = generation.Captures(custody)
    raw = captures.take(folder / "request.json", args.request_sha256, 65536)
    request = module._decode(raw)
    require(type(request) is dict and set(request) == {"schema", "profile", "source", "source_map_sha256",
        "baseline_manifest", "baseline_manifest_sha256", "lineage", "inputs", "interrupted"}
        and request["schema"] == policy.BUILD_SCHEMA and request["profile"] == policy.PROFILE
        and type(request["interrupted"]) is bool, "closed internal construction request required")
    from hepta.hia_module_compiler_v9_generation_producer import require_checkout
    require_checkout(request["source"])
    baseline = module.ModuleV9Selection(request["baseline_manifest"], request["baseline_manifest_sha256"])
    source_raw, source_captures = module.capture_sources()
    require(request["source_map_sha256"] == digest(source_raw)
        and baseline.proof["head"] == request["source"]["head"]
        and request["lineage"]["source"] == request["source"], "construction source changed")
    require(set(request["inputs"]) == {"object-compiler.image.bin", "frontend.hepta", "cli-packer.hepta"},
            "closed internal image and source inventory required")
    values = {name: captures.take(folder / name, pin, LIMIT) for name, pin in request["inputs"].items()}
    compiler = values["object-compiler.image.bin"]
    reference = captures.take(Path(request["baseline_manifest"]).parent / "cold-compiler.image.bin",
                              module.COLD_IMAGE_SHA, LIMIT)
    require(len(compiler) == 628500 and compiler[:len(reference)] == reference
            and digest(compiler) == policy.OBJECT_IMAGE_SHA
            and request["lineage"]["selected_image_sha256"] == digest(compiler),
            "only the fixed complete object-derived compiler image is callable")
    for role, name in policy.SOURCE_ROLES:
        require(values[role + ".hepta"] == captures.take(ROOT / name, maximum=LIMIT),
                "native construction source differs")
    rows, products = [], {}

    def invoke(name, image, source):
        before = {"name": name, "image_sha256": digest(image), "source_sha256": digest(source),
            "source_bytes": len(source), "output_bytes": LIMIT, "workspace_bytes": LIMIT,
            "output_initial_sha256": digest(b"\xa5" * LIMIT), "workspace_initial_sha256": digest(bytes(LIMIT)),
            "slot_abi": False}
        save(folder / ("case-" + name + ".source.bin"), source)
        save(folder / ("invoke-" + name + ".request.json"), wire(before))
        engine = Compiler(folder, Image(image, digest(image)), image)
        started = time.monotonic_ns()
        row, out, work = engine.invoke(name, source, b"\xa5" * LIMIT, bytes(LIMIT))
        row.update(native_started_ns=started, native_finished_ns=time.monotonic_ns())
        rows.append(row)
        save(folder / ("invoke-" + name + ".observation.json"), wire(row))
        require(0 < row["core_u32"] <= LIMIT and out[row["core_u32"]:] ==
                b"\xa5" * (LIMIT - row["core_u32"]), "native product extent or untouched tail differs")
        return out[:row["core_u32"]]

    for role, _name in policy.SOURCE_ROLES:
        product = invoke("compile-" + role, compiler, values[role + ".hepta"])
        require(product == captures.take(Path(request["baseline_manifest"]).parent / (role + ".image.bin"),
                maximum=LIMIT), "complete object compiler changed the original frontend or packer")
        products[role] = product
    from tools.generate_hia_core_json_cli import MAGIC
    frame = struct.pack("<4Q", MAGIC, len(products["frontend"]), len(compiler), 1) + products["frontend"] + compiler
    require(len(frame) <= LIMIT, "original one-MiB native CLI frame exceeded")
    cli = invoke("native-cli-pack", products["cli-packer"], frame)
    require(cli == policy.cli_layout(products["frontend"], compiler), "HIA packer complete composition differs")
    require([row["name"] for row in rows] == list(policy.CALLS), "all three actual native calls required")
    captures.recheck()
    baseline.check()
    for item in source_captures:
        require(module._read(item.path, module.SOURCE_FILE_LIMIT) == item, "source custody changed in native child")
    require(module.capture_sources()[0] == source_raw, "native construction source set changed")
    observation = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE,
        "request_sha256": args.request_sha256, "native_calls": 3, "observations": rows,
        "product_admitted": False, "interrupted": request["interrupted"]}
    save(folder / ("interrupted-native.json" if request["interrupted"] else "native-result.json"), wire(observation))
    if request["interrupted"]:
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("controlled SIGTERM did not terminate the native owner")


def publish(output, files, lineage, baseline, closure_root, closure_pin, worker_report, worker_pin, controller_binding, check):
    """A complete manifest is the publication marker; failures withdraw our link."""
    from hepta.hia_program_selfhost import _OutputDirectory, manifest_value
    directory = _OutputDirectory(output)
    install = None
    marker_identity = None
    marker = output / "installation-files" / policy.MANIFEST_NAME
    try:
        directory.check()
        policy.check_controller_binding(files, lineage, controller_binding, policy.Captures())
        os.mkdir("installation-files", 0o700, dir_fd=directory.fd)
        made = os.stat("installation-files", dir_fd=directory.fd, follow_symlinks=False)
        install = _OutputDirectory(output / "installation-files")
        require(install.identity == (made.st_dev, made.st_ino), "new installation directory was replaced")
        for name, raw in files.items():
            require(name in policy.FILES and len(raw) <= LIMIT, "bounded installation file required")
            save(install.anchor / name, raw)
        require(set(files) == set(policy.FILES), "closed complete installation inventory required")
        executable = output / "installation-files" / "hia-core-json"
        directory.check()
        install.check()
        legacy = manifest_value(executable, compiler_sha256=digest(files["object-compiler.image.bin"]),
            frontend_sha256=digest(files["frontend.image.bin"]), packer_sha256=digest(files["cli-packer.image.bin"]),
            cold_report_sha256=None,
            source_sha256={name: module._decode(files["source-map.json"])["files"][name]["sha256"]
                for name in module.LEGACY_SOURCES})
        legacy_raw = wire(legacy)
        save(install.anchor / "compiler-manifest.json", legacy_raw)
        value = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": module.TARGET,
            "qualification": "development", "scope": policy.scope(),
            "source_map_sha256": digest(files["source-map.json"]),
            "baseline_module_manifest": str(baseline.base_path.parent / "module-manifest.json"),
            "baseline_module_manifest_sha256": baseline.sha256, "closure_root": str(closure_root),
            "closure_result_sha256": closure_pin, "worker_report": str(worker_report),
            "worker_report_sha256": worker_pin, "compiler_manifest_sha256": digest(legacy_raw),
            "controller": controller_binding,
            "files": {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in files.items()}}
        raw = wire(value)
        require(len(raw) <= module.MANIFEST_LIMIT, "installation manifest exceeds its bound")
        pending = ".object-manifest.pending"
        save(install.anchor / pending, raw)
        stat = os.stat(pending, dir_fd=install.fd, follow_symlinks=False)
        marker_identity = (stat.st_dev, stat.st_ino)
        check()
        directory.check()
        install.check()
        os.link(pending, policy.MANIFEST_NAME, src_dir_fd=install.fd, dst_dir_fd=install.fd, follow_symlinks=False)
        os.unlink(pending, dir_fd=install.fd)
        os.fsync(install.fd)
        os.fsync(directory.fd)
        check()
        directory.check()
        install.check()
        selected = policy.CompleteObjectSelection(marker, digest(raw))
        require(policy.same(selected.lineage, lineage), "published selected lineage differs")
        directory.check()
        install.check()
        return {"path": str(marker), "sha256": digest(raw), "bytes": len(raw),
                "producer": selected.identity()}
    except BaseException:
        if install is not None and marker_identity is not None:
            try:
                current = os.stat(policy.MANIFEST_NAME, dir_fd=install.fd, follow_symlinks=False)
                if (current.st_dev, current.st_ino) == marker_identity:
                    os.unlink(policy.MANIFEST_NAME, dir_fd=install.fd)
                    os.fsync(install.fd)
            except FileNotFoundError:
                pass
        raise
    finally:
        if install is not None:
            install.close()
        directory.close()


def stage_files(output, files, check):
    """Retain the bounded child's products without a selectable manifest."""
    from hepta.hia_program_selfhost import _OutputDirectory
    directory, staged = _OutputDirectory(output), None
    try:
        directory.check()
        os.mkdir("prepared-files", 0o700, dir_fd=directory.fd)
        made = os.stat("prepared-files", dir_fd=directory.fd, follow_symlinks=False)
        staged = _OutputDirectory(output / "prepared-files")
        require(staged.identity == (made.st_dev, made.st_ino), "new prepared directory was replaced")
        require(set(files) == set(policy.FILES), "closed prepared file inventory required")
        for name, raw in files.items():
            require(len(raw) <= LIMIT, "prepared product exceeds its original bound")
            directory.check()
            staged.check()
            save(staged.anchor / name, raw)
        os.fsync(staged.fd)
        os.fsync(directory.fd)
        check()
        directory.check()
        staged.check()
        require(not (output / "installation-files").exists(), "controller cannot publish a selectable installation")
        return {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in files.items()}
    finally:
        if staged is not None:
            staged.close()
        directory.close()


def controller(args):
    from experiments.hia_compiler_object_closure import run as fixture
    from tools.hia_selfhost_process_owner import run_owned
    output, folder = args.output, args.output / "native"
    folder.mkdir(mode=0o700)
    report = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "status": "HOLD",
              "native_calls": 0, "production_activated": False, "public_resource_exports_enabled": False}
    try:
        source = fixture.validate_source(ROOT, args.expected_head)
        baseline = module.ModuleV9Selection(args.module_manifest, args.module_manifest_sha256)
        source_raw, source_captures = module.capture_sources()
        captures = policy.Captures()
        obj, image, lineage = policy.admit_closure(args.closure_root, args.closure_result_sha256,
            baseline, args.worker_report, args.worker_report_sha256, captures)
        require(lineage["source"] == source, "closure belongs to another exact checkout")
        inputs = {"object-compiler.image.bin": image,
            **{role + ".hepta": captures.take(ROOT / name, maximum=LIMIT) for role, name in policy.SOURCE_ROLES}}
        for name, raw in inputs.items():
            save(folder / name, raw)
        request = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "source": source,
            "source_map_sha256": digest(source_raw), "baseline_manifest": str(args.module_manifest),
            "baseline_manifest_sha256": args.module_manifest_sha256, "lineage": lineage,
            "inputs": {name: generation.file_pin(captures.selection.capture_file(folder / name, LIMIT)) for name in inputs},
            "interrupted": args.interrupt_after_native}
        request_raw = wire(request)
        save(folder / "request.json", request_raw)
        owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--output", str(folder),
            "--child", "--request-sha256", digest(request_raw)], cwd=folder, env=generation.CLEAN_ENV,
            stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
            receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
        generation.validate_owner(owner, interrupted=args.interrupt_after_native)
        native_raw = captures.take(folder /
            ("interrupted-native.json" if args.interrupt_after_native else "native-result.json"), maximum=LIMIT)
        native = module._decode(native_raw)
        require(type(native) is dict and [row["name"] for row in native["observations"]] == list(policy.CALLS),
                "complete ordered native output required")
        products = {}
        for name, row in zip(("frontend.image.bin", "cli-packer.image.bin", "hia-core-json"),
                             native["observations"], strict=True):
            raw = captures.take(folder / row["output_storage"], maximum=LIMIT + 32)[16:-16]
            require(type(row["core_u32"]) is int and 0 < row["core_u32"] <= len(raw), "native output extent invalid")
            products[name] = raw[:row["core_u32"]]
        proof = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "source": source,
            "source_map_sha256": digest(source_raw), "lineage": lineage, "native_directory": str(folder),
            "request_sha256": digest(request_raw), "native_sha256": digest(native_raw),
            "owner": owner, "interrupted": args.interrupt_after_native, "native_calls": 3}
        files = {"source-map.json": source_raw, "complete-compiler.o": obj, "object-compiler.image.bin": image,
            **products, "build-request.json": request_raw, "build-native.json": native_raw,
            "build-owner.json": captures.take(folder / "owner.json", owner["receipt_sha256"], LIMIT),
            "build-observations.json": wire(proof)}
        policy.check_native_build(files, lineage, baseline, captures, interrupted=args.interrupt_after_native)

        def check():
            baseline.check()
            captures.recheck()
            for item in source_captures:
                require(module._read(item.path, module.SOURCE_FILE_LIMIT) == item, "source inode or bytes changed")
            require(module.capture_sources()[0] == source_raw
                    and fixture.validate_source(ROOT, args.expected_head) == source, "exact source closure changed")

        check()
        report.update(native_calls=3, owner=owner, lineage=lineage,
                      original_owned_storage_reconciled_after_ECHILD=True)
        if args.interrupt_after_native:
            require(not (output / "installation-files").exists(), "interrupted build published an installation")
            report.update(status="COMPLETE_OBJECT_INSTALLATION_INTERRUPTED_NOT_ADMITTED", installed=False)
        else:
            prepared = stage_files(output, files, check)
            report.update(status="COMPLETE_OBJECT_COMPILER_WORKER_INSTALLATION_PREPARED",
                          installed=False, prepared_files=prepared)
            if args.interrupt_controller_after_prepare:
                save(output / "report.json", wire(report))
                os.kill(os.getpid(), signal.SIGTERM)
                raise AssertionError("controlled controller SIGTERM did not terminate")
        return 0
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        save(output / "report.json", wire(report))
        print(json.dumps(report, sort_keys=True), flush=True)


def finish_publication(args, owner):
    """Only the parent may publish, after the original outer owner is reaped."""
    from experiments.hia_compiler_object_closure import run as fixture
    generation.validate_owner(owner, seconds=180)
    report_raw = module._read(args.output / "report.json", LIMIT).raw
    report = module._decode(report_raw)
    expected = ("COMPLETE_OBJECT_INSTALLATION_INTERRUPTED_NOT_ADMITTED" if args.interrupt_after_native
                else "COMPLETE_OBJECT_COMPILER_WORKER_INSTALLATION_PREPARED")
    require(report["status"] == expected and type(report["native_calls"]) is int
            and report["native_calls"] == 3 and report["installed"] is False,
            "complete unpublished original native construction required")
    if args.interrupt_after_native:
        require(not (args.output / "installation-files").exists()
                and not (args.output / "prepared-files").exists(), "interrupted owner published products")
        return {"status": expected, "report_sha256": digest(report_raw), "native_calls": 3,
                "installed": False, "installation": None}
    require(type(report["prepared_files"]) is dict and set(report["prepared_files"]) == set(policy.FILES),
            "all prepared products are required before publication")
    captures = policy.Captures()
    files = {}
    for name in policy.FILES:
        raw = captures.take(args.output / "prepared-files" / name, maximum=LIMIT)
        require(policy.same(report["prepared_files"][name], {"bytes": len(raw), "sha256": digest(raw)}),
                "prepared file differs from the completed controller")
        files[name] = raw
    baseline = module.ModuleV9Selection(args.module_manifest, args.module_manifest_sha256)
    source_raw, source_captures = module.capture_sources()
    obj, image, lineage = policy.admit_closure(args.closure_root, args.closure_result_sha256,
        baseline, args.worker_report, args.worker_report_sha256, captures)
    require(files["complete-compiler.o"] == obj and files["object-compiler.image.bin"] == image
            and files["source-map.json"] == source_raw, "completed controller products changed")
    policy.check_native_build(files, lineage, baseline, captures)
    binding = {"directory": str(args.output), "owner": owner, "report_sha256": digest(report_raw)}
    policy.check_controller_binding(files, lineage, binding, captures)

    def check():
        baseline.check()
        captures.recheck()
        for item in source_captures:
            require(module._read(item.path, module.SOURCE_FILE_LIMIT) == item, "publication source inode or bytes changed")
        require(module.capture_sources()[0] == source_raw
                and fixture.validate_source(ROOT, args.expected_head) == lineage["source"],
                "exact source changed after the controller completed")

    check()
    selected = publish(args.output, files, lineage, baseline, args.closure_root, args.closure_result_sha256,
                       args.worker_report, args.worker_report_sha256, binding, check)
    return {"status": "COMPLETE_OBJECT_COMPILER_WORKER_INSTALLATION_PUBLISHED",
            "report_sha256": digest(report_raw), "native_calls": 3, "installed": True, "installation": selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head")
    parser.add_argument("--module-manifest", type=Path)
    parser.add_argument("--module-manifest-sha256")
    parser.add_argument("--closure-root", type=Path)
    parser.add_argument("--closure-result-sha256")
    parser.add_argument("--worker-report", type=Path)
    parser.add_argument("--worker-report-sha256")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--interrupt-after-native", action="store_true")
    parser.add_argument("--interrupt-controller-after-prepare", action="store_true")
    parser.add_argument("--controller", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--request-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(not (args.interrupt_after_native and args.interrupt_controller_after_prepare),
            "choose only one precise owner interruption")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            "isolated no-site no-bytecode Python required")
    require(not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ), "ambient native or runtime selectors refused")
    _root, args.output = generation.validate_external_paths(ROOT, args.output)
    if args.child:
        require(not args.controller and generation.valid_digest(args.request_sha256, 64), "internal request pin required")
        return child(args) or 0
    require(generation.valid_digest(args.expected_head, 40)
        and all(generation.valid_digest(value, 64) for value in (args.module_manifest_sha256,
            args.closure_result_sha256, args.worker_report_sha256))
        and all(path is not None and path.is_absolute() for path in
            (args.module_manifest, args.closure_root, args.worker_report)),
        "explicit fresh source, baseline, closure and original Worker pins required")
    if args.controller:
        return controller(args)
    from experiments.hia_compiler_object_closure import run as fixture
    fixture.validate_source(ROOT, args.expected_head)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    from tools.hia_selfhost_process_owner import run_owned
    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
        "--expected-head", args.expected_head, "--module-manifest", str(args.module_manifest),
        "--module-manifest-sha256", args.module_manifest_sha256, "--closure-root", str(args.closure_root),
        "--closure-result-sha256", args.closure_result_sha256, "--worker-report", str(args.worker_report),
        "--worker-report-sha256", args.worker_report_sha256, "--output", str(args.output), "--controller"]
    if args.interrupt_after_native:
        command.append("--interrupt-after-native")
    if args.interrupt_controller_after_prepare:
        command.append("--interrupt-controller-after-prepare")
    owner = run_owned(command, cwd=args.output, env=generation.CLEAN_ENV,
        stdout_path=args.output / "controller.stdout.raw", stderr_path=args.output / "controller.stderr.raw",
        receipt_path=args.output / "controller-owner.json", qualification_seconds=180, cleanup_seconds=3)
    result = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "status": "HOLD", "owner": owner}
    try:
        result.update(finish_publication(args, owner))
        return 0
    except Exception as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        return 1
    finally:
        save(args.output / "result.json", wire(result))
        print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
