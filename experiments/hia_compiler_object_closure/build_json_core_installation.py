"""Construct the private complete-object/Core/JSON installation.

Only the fixed complete compiler's internal f0 is invoked. Two original native
owners perform one Core and two JSON compilations. The outer controller cannot
publish; its parent requires completed 180+3 ownership and ECHILD first.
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

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from hepta import hia_object_core_json_producer as policy
from experiments.hia_compiler_modules_v9_generations import run as generation
from experiments.hia_compiler_object_closure import run as fixture

module, objects = policy.module, policy.object_install
LIMIT = policy.LIMIT
require, digest, wire, save = policy.require, policy.digest, policy.wire, generation.save


def check_source(source, source_raw, snapshots, selected, captures):
    selected.check()
    captures.recheck()
    for item in snapshots:
        require(module._read(item.path, module.SOURCE_FILE_LIMIT) == item, "original source custody changed")
    require(policy.capture_sources()[0] == source_raw
        and fixture.validate_source(ROOT, source["head"]) == source, "complete current source closure changed")


class _NativeInputs:
    """Child-local inputs; the controller retains full historical admission.

    This view cannot select a producer or publish an installation. It binds the
    current manifest, complete object/image, baseline and source files without
    retaining the separate 34-call historical backing a second time inside the
    original 256 MiB native child.
    """
    def __init__(self, manifest, pin, source, source_raw):
        from copy import deepcopy
        from hepta.hia_module_compiler_v9_generation_producer import require_checkout
        require_checkout(source)
        require(isinstance(manifest, Path),
                "explicit original object manifest path required")
        require(manifest.is_absolute() and manifest.resolve(strict=True) == manifest
            and manifest.name == objects.MANIFEST_NAME and manifest.parent.name == "installation-files"
            and ROOT not in manifest.parents and module._digest(pin),
            "canonical external object manifest and exact pin required")
        self.captures = objects.Captures()
        raw = self.captures.take(manifest, pin, module.MANIFEST_LIMIT)
        value = module._decode(raw)
        require(type(value) is dict and set(value) == objects.MANIFEST_KEYS
            and value["schema"] == objects.SCHEMA and value["profile"] == objects.PROFILE
            and value["target"] == module.TARGET and value["qualification"] == "development"
            and policy.same(value["scope"], objects.scope())
            and type(value["files"]) is dict and set(value["files"]) == set(objects.FILES)
            and all(module._digest(value[key]) for key in ("source_map_sha256",
                "baseline_module_manifest_sha256", "closure_result_sha256",
                "worker_report_sha256", "compiler_manifest_sha256")),
            "closed original object installation required in native child")
        self.baseline = module.ModuleV9Selection(
            value["baseline_module_manifest"], value["baseline_module_manifest_sha256"])
        require(self.baseline.proof["head"] == source["head"]
            and value["source_map_sha256"] == digest(source_raw),
            "native input source and baseline differ")
        files = {}
        for name in objects.FILES:
            data = self.captures.take(manifest.parent / name, maximum=LIMIT)
            require(policy.same(value["files"][name], {"bytes": len(data), "sha256": digest(data)}),
                    "current installed object file differs in native child: " + name)
            files[name] = data
        require(files["source-map.json"] == source_raw, "native current source roster differs")
        self.base_path = manifest.parent / "compiler-manifest.json"
        self.captures.take(self.base_path, value["compiler_manifest_sha256"], module.MANIFEST_LIMIT)
        reference = self.captures.take(self.baseline.base_path.parent / "cold-compiler.image.bin",
                                       module.COLD_IMAGE_SHA, LIMIT)
        image, _binding = fixture.bind_object(files["complete-compiler.o"], reference)
        require(image == files["object-compiler.image.bin"] and digest(image) == objects.OBJECT_IMAGE_SHA,
                "whole original compiler object and installed image differ")
        self.checkout, self.sha256 = deepcopy(source), pin
        self._baseline = self.baseline
        self._metadata = wire({"source": self.checkout, "manifest_sha256": self.sha256,
                               "base_path": str(self.base_path)})
        self.check()

    def check(self):
        from hepta.hia_module_compiler_v9_generation_producer import require_checkout
        require(self.baseline is self._baseline
            and wire({"source": self.checkout, "manifest_sha256": self.sha256,
                      "base_path": str(self.base_path)}) == self._metadata,
            "native input metadata changed")
        require_checkout(self.checkout)
        self.baseline.check()
        self.captures.recheck()


def child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = args.output.resolve(strict=True)
    require(folder == args.output and Path.cwd() == folder, "original native working directory required")
    _build, _module, _custody, _observer, _transport, Image, Compiler = generation.bootstrap(ROOT, folder)
    captures = objects.Captures()
    request_raw = captures.take(folder / "request.json", args.request_sha256, 65536)
    request = module._decode(request_raw)
    require(type(request) is dict and set(request) == {"schema", "profile", "stage", "source",
        "source_map_sha256", "object_manifest", "object_manifest_sha256", "compiler_image_sha256",
        "inputs", "interrupted"} and request["schema"] == policy.BUILD_SCHEMA
        and request["profile"] == policy.PROFILE and request["stage"] == args.stage
        and type(request["object_manifest"]) is str and module._digest(request["object_manifest_sha256"])
        and type(request["interrupted"]) is bool and type(request["inputs"]) is dict,
        "closed pinned original construction request required")
    manifest = Path(request["object_manifest"])
    source_raw, snapshots = policy.capture_sources()
    selected = _NativeInputs(manifest, request["object_manifest_sha256"], request["source"], source_raw)
    require(policy.same(request, policy.request_value(args.stage, selected, manifest, source_raw,
        request["inputs"], interrupted=request["interrupted"])), "exact original object compiler request required")
    values = {name: captures.take(folder / name, pin, LIMIT) for name, pin in request["inputs"].items()}
    image = values["object-compiler.image.bin"]
    require(digest(image) == objects.OBJECT_IMAGE_SHA and
        image == captures.take(selected.base_path.parent / "object-compiler.image.bin", objects.OBJECT_IMAGE_SHA, LIMIT),
        "complete original object-derived compiler image required")
    rows = []
    for role in policy.STAGES[args.stage]:
        prefix, path, _schema = policy.ROLES[role]
        source = values[prefix + ".input.bin"]
        require(source == captures.take(ROOT / path, maximum=LIMIT), "complete original owner source required")
        name = policy.CALLS[role]
        save(folder / ("case-" + name + ".source.bin"), source)
        save(folder / ("invoke-" + name + ".request.json"), wire({
            "name": name, "image_sha256": digest(image), "source_sha256": digest(source),
            "source_bytes": len(source), "output_bytes": LIMIT, "workspace_bytes": LIMIT,
            "output_initial_sha256": digest(b"\xa5" * LIMIT), "workspace_initial_sha256": digest(bytes(LIMIT)),
            "slot_abi": False}))
        engine = Compiler(folder, Image(image, digest(image)), image)
        started = time.monotonic_ns()
        row, output, workspace = engine.invoke(name, source, b"\xa5" * LIMIT, bytes(LIMIT))
        row.update(native_started_ns=started, native_finished_ns=time.monotonic_ns())
        save(folder / ("invoke-" + name + ".observation.json"), wire(row))
        require(type(row["core_u32"]) is int and 0 < row["core_u32"] <= LIMIT
            and len(output) == len(workspace) == LIMIT
            and output[row["core_u32"]:] == b"\xa5" * (LIMIT - row["core_u32"]),
            "complete bounded owner image and untouched output tail required")
        rows.append(row)
    check_source(selected.checkout, source_raw, snapshots, selected, captures)
    native = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "stage": args.stage,
        "request_sha256": digest(request_raw), "compiler_image_sha256": digest(image),
        "native_calls": len(rows), "observations": rows, "interrupted": request["interrupted"],
        "product_admitted": False, "source_unchanged": True}
    save(folder / ("interrupted-native.json" if request["interrupted"] else "native-result.json"), wire(native))
    if request["interrupted"]:
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("controlled native SIGTERM did not terminate")


def stage_files(output, files, check):
    from hepta.hia_program_selfhost import _OutputDirectory
    directory, staged = _OutputDirectory(output), None
    try:
        directory.check()
        os.mkdir("prepared-files", 0o700, dir_fd=directory.fd)
        made = os.stat("prepared-files", dir_fd=directory.fd, follow_symlinks=False)
        staged = _OutputDirectory(output / "prepared-files")
        require(staged.identity == (made.st_dev, made.st_ino), "prepared directory was replaced")
        require(set(files) == set(policy.FILES), "all prepared three-owner files required")
        for name, raw in files.items():
            require(type(raw) is bytes and 0 < len(raw) <= LIMIT, "bounded prepared file required")
            directory.check();staged.check()
            save(staged.anchor / name, raw)
        os.fsync(staged.fd);os.fsync(directory.fd)
        check()
        directory.check();staged.check()
        require(not (output / "installation-files").exists(), "controller may not publish an installation")
        return {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in files.items()}
    finally:
        if staged is not None:
            staged.close()
        directory.close()


def controller(args):
    from tools.hia_selfhost_process_owner import run_owned
    report = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE, "status": "HOLD",
        "native_calls": 0, "installed": False, "production_activated": False,
        "public_resource_exports_enabled": False}
    try:
        source = fixture.validate_source(ROOT, args.expected_head)
        selected = objects.CompleteObjectSelection(args.object_manifest, args.object_manifest_sha256)
        require(policy.same(source, selected.checkout), "object compiler belongs to another checkout")
        captures = objects.Captures()
        source_raw, snapshots = policy.capture_sources()
        files, owners = {"source-map.json": source_raw}, {}
        image = captures.take(selected.base_path.parent / "object-compiler.image.bin", objects.OBJECT_IMAGE_SHA, LIMIT)
        for stage, roles in policy.STAGES.items():
            folder = args.output / (stage + "-native")
            folder.mkdir(mode=0o700)
            inputs = {"object-compiler.image.bin": image,
                **{policy.ROLES[role][0] + ".input.bin":
                    captures.take(ROOT / policy.ROLES[role][1], maximum=LIMIT) for role in roles}}
            for name, raw in inputs.items():
                save(folder / name, raw)
            interrupted = args.interrupt_stage == stage
            pins = {name: generation.file_pin(captures.selection.capture_file(folder / name, LIMIT)) for name in inputs}
            request = policy.request_value(stage, selected, args.object_manifest, source_raw, pins, interrupted=interrupted)
            request_raw = wire(request)
            save(folder / "request.json", request_raw)
            owner = run_owned([sys.executable, "-I", "-S", "-B", str(ROOT / policy.BUILDER),
                "--output", str(folder), "--child", "--stage", stage, "--request-sha256", digest(request_raw)],
                cwd=folder, env=generation.CLEAN_ENV, stdout_path=folder / "child.stdout.raw",
                stderr_path=folder / "child.stderr.raw", receipt_path=folder / "owner.json",
                qualification_seconds=20, cleanup_seconds=3)
            generation.validate_owner(owner, interrupted=interrupted)
            native_raw = captures.take(folder /
                ("interrupted-native.json" if interrupted else "native-result.json"), maximum=LIMIT)
            native = module._decode(native_raw)
            require(type(native) is dict and type(native.get("observations")) is list
                and len(native["observations"]) == len(roles), "whole original stage observations required")
            for role, row in zip(roles, native["observations"], strict=True):
                prefix, _source, schema = policy.ROLES[role]
                require(type(row) is dict and row.get("name") == policy.CALLS[role]
                    and row.get("output_storage") == "owned-cfg-" + policy.CALLS[role] + "-output.bin"
                    and type(row.get("core_u32")) is int and 0 < row["core_u32"] <= LIMIT,
                    "fixed original complete native output required")
                full = captures.take(folder / row["output_storage"], maximum=LIMIT + 32)
                product = full[16:16 + row["core_u32"]]
                files[prefix + ".input.bin"] = inputs[prefix + ".input.bin"]
                files[prefix + ".image.bin"] = product
                files[prefix + ".manifest.json"] = wire({"schema": schema,
                    "source_sha256": digest(inputs[prefix + ".input.bin"]), "image_path": prefix + ".image.bin",
                    "image_sha256": digest(product), "compiler_sha256": objects.OBJECT_IMAGE_SHA})
            files.update({stage + "-request.json": request_raw, stage + "-native.json": native_raw,
                stage + "-owner.json": captures.take(folder / "owner.json", owner["receipt_sha256"], LIMIT),
                stage + "-build.json": wire({"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE,
                    "stage": stage, "source": source, "source_map_sha256": digest(source_raw),
                    "native_directory": str(folder), "request_sha256": digest(request_raw),
                    "native_sha256": digest(native_raw), "owner": owner, "native_calls": len(roles),
                    "interrupted": interrupted})})
            policy.check_stage(files, stage, selected, args.object_manifest, captures, interrupted=interrupted)
            owners[stage] = owner
            report["native_calls"] += len(roles)
            check_source(source, source_raw, snapshots, selected, captures)
            if interrupted:
                require(not (args.output / "installation-files").exists()
                    and not (args.output / "prepared-files").exists(), "interrupted construction published an installation")
                report.update(status="COMPLETE_OBJECT_JSON_CORE_INTERRUPTED_NOT_ADMITTED",
                    source=source, interrupted_stage=stage, owners=owners,
                    object_manifest=str(args.object_manifest), object_manifest_sha256=selected.sha256,
                    original_owned_storage_reconciled_after_ECHILD=True)
                return 0
        manifests = {role: files[prefix + ".manifest.json"]
                     for role, (prefix, _source, _schema) in policy.ROLES.items()}
        files["core-helpers.json"] = wire(policy.core_install.helper_value(digest(manifests["core_admission"])))
        files["private-json-owners.json"] = wire(policy.descriptor(manifests))
        check = lambda: check_source(source, source_raw, snapshots, selected, captures)
        check()
        report.update(status="COMPLETE_OBJECT_JSON_CORE_INSTALLATION_PREPARED",
            source=source, object_manifest=str(args.object_manifest), object_manifest_sha256=selected.sha256,
            owners=owners, original_owned_storage_reconciled_after_ECHILD=True,
            prepared_files=stage_files(args.output, files, check))
        if args.interrupt_controller_after_prepare:
            save(args.output / "report.json", wire(report))
            os.kill(os.getpid(), signal.SIGTERM)
            raise AssertionError("controlled controller SIGTERM did not terminate")
        return 0
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        save(args.output / "report.json", wire(report))
        print(json.dumps(report, sort_keys=True), flush=True)


def publish(args, files, selected, binding, check):
    from hepta.hia_program_selfhost import _OutputDirectory
    directory, install, marker_identity = _OutputDirectory(args.output), None, None
    try:
        directory.check()
        policy.check_controller(files, selected, args.object_manifest, binding, objects.Captures())
        os.mkdir("installation-files", 0o700, dir_fd=directory.fd)
        made = os.stat("installation-files", dir_fd=directory.fd, follow_symlinks=False)
        install = _OutputDirectory(args.output / "installation-files")
        require(install.identity == (made.st_dev, made.st_ino), "new installation directory was replaced")
        require(set(files) == set(policy.FILES) and sum(map(len, files.values())) <= 8 << 20,
                "closed bounded complete installation required")
        for name, raw in files.items():
            require(type(raw) is bytes and 0 < len(raw) <= LIMIT, "bounded installation artifact required")
            directory.check();install.check()
            save(install.anchor / name, raw)
        value = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": module.TARGET,
            "qualification": "development", "scope": policy.scope(), "checkout": selected.checkout,
            "source_map_sha256": digest(files["source-map.json"]),
            "object_manifest": str(args.object_manifest), "object_manifest_sha256": selected.sha256,
            "controller": binding, "files": {name: {"bytes": len(raw), "sha256": digest(raw)}
                                            for name, raw in files.items()}}
        policy.check_header(value)
        raw = wire(value)
        require(len(raw) <= module.MANIFEST_LIMIT, "outer manifest exceeds its finite bound")
        pending = ".object-json-core-manifest.pending"
        save(install.anchor / pending, raw)
        made = os.stat(pending, dir_fd=install.fd, follow_symlinks=False)
        marker_identity = (made.st_dev, made.st_ino)
        check()
        directory.check();install.check()
        for name, expected in files.items():
            require(module._read(args.output / "installation-files" / name, LIMIT).raw == expected,
                    "staged selected file changed")
        os.link(pending, policy.MANIFEST_NAME, src_dir_fd=install.fd, dst_dir_fd=install.fd, follow_symlinks=False)
        os.unlink(pending, dir_fd=install.fd)
        os.fsync(install.fd);os.fsync(directory.fd)
        check()
        directory.check();install.check()
        path = args.output / "installation-files" / policy.MANIFEST_NAME
        admitted = policy.CompleteObjectCoreJsonSelection(path, digest(raw))
        identity = admitted.identity()
        directory.check();install.check()
        return {"manifest": str(path), "manifest_sha256": digest(raw), "bytes": len(raw), "composition": identity}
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


def finish_publication(args, owner):
    generation.validate_owner(owner, seconds=180)
    captures = objects.Captures()
    report_raw = captures.take(args.output / "report.json", maximum=LIMIT)
    report = module._decode(report_raw)
    selected = objects.CompleteObjectSelection(args.object_manifest, args.object_manifest_sha256)
    if args.interrupt_stage is not None:
        stage = args.interrupt_stage
        expected = sum(len(roles) for name, roles in policy.STAGES.items()
                       if name == "core" or name == stage)
        require(report.get("status") == "COMPLETE_OBJECT_JSON_CORE_INTERRUPTED_NOT_ADMITTED"
            and report.get("interrupted_stage") == stage
            and type(report.get("native_calls")) is int and report["native_calls"] == expected
            and report.get("installed") is False
            and not (args.output / "installation-files").exists()
            and not (args.output / "prepared-files").exists(), "interrupted construction was promoted")
        generation.validate_owner(report["owners"][stage], interrupted=True)
        return {"status": report["status"], "native_calls": expected, "interrupted_stage": stage,
            "report_sha256": digest(report_raw), "installed": False, "installation": None}
    source_raw, snapshots = policy.capture_sources()
    files = {}
    require(type(report.get("prepared_files")) is dict and set(report["prepared_files"]) == set(policy.FILES),
            "whole unpublished controller file roster required")
    for name in policy.FILES:
        raw = captures.take(args.output / "prepared-files" / name, maximum=LIMIT)
        require(policy.same(report["prepared_files"][name], {"bytes": len(raw), "sha256": digest(raw)}),
                "prepared file differs from completed controller")
        files[name] = raw
    require(files["source-map.json"] == source_raw, "current source closure differs")
    for stage in policy.STAGES:
        policy.check_stage(files, stage, selected, args.object_manifest, captures)
    binding = {"directory": str(args.output), "owner": owner, "report_sha256": digest(report_raw)}
    policy.check_controller(files, selected, args.object_manifest, binding, captures)
    check = lambda: check_source(selected.checkout, source_raw, snapshots, selected, captures)
    check()
    installed = publish(args, files, selected, binding, check)
    return {"status": "COMPLETE_OBJECT_JSON_CORE_INSTALLATION_PUBLISHED", "native_calls": 3,
        "report_sha256": digest(report_raw), "installed": True, "installation": installed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head")
    parser.add_argument("--object-manifest", type=Path)
    parser.add_argument("--object-manifest-sha256")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--interrupt-stage", choices=tuple(policy.STAGES))
    parser.add_argument("--interrupt-controller-after-prepare", action="store_true")
    parser.add_argument("--controller", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--stage", choices=tuple(policy.STAGES), help=argparse.SUPPRESS)
    parser.add_argument("--request-sha256", help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(not (args.interrupt_stage is not None and args.interrupt_controller_after_prepare),
            "one precise original interruption control required")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            "isolated no-site no-bytecode Python required")
    require(not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ), "ambient selectors refused")
    _root, args.output = generation.validate_external_paths(ROOT, args.output)
    if args.child:
        require(not args.controller and args.stage in policy.STAGES
            and generation.valid_digest(args.request_sha256, 64), "original internal stage request required")
        return child(args) or 0
    require(args.stage is None and args.request_sha256 is None
        and generation.valid_digest(args.expected_head, 40)
        and generation.valid_digest(args.object_manifest_sha256, 64)
        and args.object_manifest is not None and args.object_manifest.is_absolute(),
        "exact fresh source and complete-object installation pins required")
    if args.controller:
        return controller(args)
    fixture.validate_source(ROOT, args.expected_head)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    from tools.hia_selfhost_process_owner import run_owned
    command = [sys.executable, "-I", "-S", "-B", str(ROOT / policy.BUILDER),
        "--expected-head", args.expected_head, "--object-manifest", str(args.object_manifest),
        "--object-manifest-sha256", args.object_manifest_sha256, "--output", str(args.output), "--controller"]
    if args.interrupt_stage is not None:
        command += ["--interrupt-stage", args.interrupt_stage]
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
