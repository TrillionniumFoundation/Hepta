"""Explicit private producer for a complete Worker-object-derived compiler.

The selected compiler executes through the existing sealed Core-JSON owner.
The public generated object remains nonexecutable; its eight scalar wrappers and
resource-export refusal are unchanged. Retained observations bind a finite
construction, not a proof of arbitrary compiler inputs or host self-containment.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import struct

from . import hia_module_compiler_v9_producer as module
from .hia_program_selfhost import _Selection, SelfhostBuildRejected
from .hia_producer_scope_state import COMPILER_PRODUCER

ROOT = module.ROOT
SCHEMA = "hepta.audit.complete-object-compiler-worker-installation.v1"
PROFILE = "hia.complete-object-regenerated-compiler-linux-x86_64.v1"
WORKER_PROFILE = "complete-object-regenerated-v9-object-development-v1"
MANIFEST_NAME = "object-compiler-manifest.json"
BUILD_SCHEMA = "hepta.audit.complete-object-compiler-worker-build.v1"
LIMIT = module.LIMIT
OBJECT_IMAGE_SHA = "a304ac0d082760ebacf3a018bf608ceed765acf73658ad754576015cf3085f62"
FILES = ("source-map.json", "complete-compiler.o", "object-compiler.image.bin",
         "frontend.image.bin", "cli-packer.image.bin", "hia-core-json",
         "build-request.json", "build-native.json", "build-owner.json", "build-observations.json")
CALLS = ("compile-frontend", "compile-cli-packer", "native-cli-pack")
SOURCE_ROLES = (("frontend", "examples/hia_bootstrap/core_json_frontend.hepta"),
                ("cli-packer", "examples/hia_bootstrap/core_json_cli_packer.hepta"))
MANIFEST_KEYS = frozenset(("schema", "profile", "target", "qualification", "scope",
    "source_map_sha256", "baseline_module_manifest", "baseline_module_manifest_sha256",
    "closure_root", "closure_result_sha256", "worker_report", "worker_report_sha256",
    "compiler_manifest_sha256", "controller", "files"))
digest, wire, same = module.digest, module.canonical, module.same_json
capture_sources = module.capture_sources


def require(value, message):
    if not value:
        raise SelfhostBuildRejected("E_HIA_COMPLETE_OBJECT_INSTALLATION", message)


def scope():
    return {"default_selected": False, "release_qualified": False, "execution_authority": False,
        "object_only_runtime": True, "primitive_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "complete_compiler_functions": 126, "complete_compiler_blocks": 1520,
        "complete_compiler_operations": 8057, "construction_native_calls": 34,
        "installation_native_calls": 3, "compiler_origin": "ordinary-worker-complete-object",
        "public_resource_exports_enabled": False, "arbitrary_object_loading": False,
        "host_services_self_hosted": False, "all_input_refinement_proved": False,
        "physical_custody_restored_by_copy": False, "operator_pin_is_correctness_proof": False}


class Captures:
    """Retain each original inode once; every repeat still performs a fresh read."""
    def __init__(self):
        from experiments.hia_compiler_modules_v5_workspace import owner_selection
        self.selection = owner_selection
        self.items = {}
        self.total = 0

    def guard(self, item):
        # Compiler artifacts are nonempty; original owned stderr may be empty.
        # Keep the ordinary source reader unchanged and admit that empty evidence
        # only through the same directory-relative, no-symlink inode checks.
        if item.raw:
            guarded = module._read(item.path, len(item.raw))
            expected = item.identity[:4] + item.identity[5:]
            require(guarded.raw == item.raw and guarded.identity == expected,
                    "retained original inode or bytes changed between custody readers")
            return
        from .hia_program_selfhost import _open_directory
        directory = _open_directory(item.path.parent)
        fd = None
        try:
            fd = os.open(item.path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         dir_fd=directory)
            require(self.selection.signature(os.fstat(fd)) == item.identity
                    and os.read(fd, 1) == b""
                    and self.selection.signature(os.fstat(fd)) == item.identity
                    and self.selection.signature(os.stat(item.path.name, dir_fd=directory,
                        follow_symlinks=False)) == item.identity,
                    "empty retained evidence inode or bytes changed")
        finally:
            if fd is not None:
                os.close(fd)
            os.close(directory)

    def take(self, path, pin=None, maximum=8 << 20):
        from experiments.hia_compiler_modules_v9_generations.run import file_pin
        path = Path(path)
        item = self.selection.capture_file(path, maximum)
        self.guard(item)
        if pin is not None:
            require(digest(item.raw) == pin if type(pin) is str else same(file_pin(item), pin),
                    "retained original pin differs: " + str(path))
        prior = self.items.get(path)
        if prior is not None:
            require(prior == item, "original inode or bytes changed during admission")
        else:
            self.total += len(item.raw)
            require(len(self.items) < 2048 and self.total <= 192 << 20,
                    "complete-object retained evidence exceeds its finite bound")
            self.items[path] = item
        return item.raw

    def recheck(self):
        for item in self.items.values():
            self.guard(item)
            item.recheck()


def canonical_external_directory(value):
    require(type(value) is str and value and "\0" not in value, "explicit absolute evidence directory required")
    path = Path(value)
    require(path.is_absolute() and path.resolve(strict=True) == path and path.is_dir()
            and path != ROOT and ROOT not in path.parents, "canonical external evidence directory required")
    return path


def check_closure_counts(report):
    from experiments.hia_compiler_object_closure import run as fixture
    expected = {"schema": fixture.SCHEMA, "profile": fixture.PROFILE, "status": "PASS",
        "completed_native_calls": 34, "object_derived_compiler_calls": 11,
        "actual_candidate_flat_compiler_calls": 3, "reference_compiler_calls": 14,
        "native_hia_packer_calls": 6, "original_worker_generated_object_invocations": 0,
        "admitted_object_regenerations": 2, "admitted_flat_regenerations": 3,
        "interrupted_object_regenerations_not_admitted": 1,
        "all_products_reconciled_after_ECHILD": True, "reference_products_used_as_candidates": False}
    require(type(report) is dict and all(type(report.get(k)) is type(v) and report[k] == v
            for k, v in expected.items()), "whole original object closure and counts required")
    expected_scope = {"public_worker_changed": False, "public_resource_exports_enabled": False,
        "scalar_exports": list(fixture.EXPORTS), "host_services_self_hosted": False,
        "all_input_refinement_proved": False, "production_activated": False,
        "operator_pin_is_correctness_proof": False, "new_public_execution_authority": False,
        "wall_seconds_per_stage": 20, "cpu_seconds_per_stage": 10,
        "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20, "cleanup_seconds": 3}
    require(same(report.get("scope"), expected_scope), "original closure authority or budget changed")
    rows = report.get("stages")
    require(type(rows) is list and len(rows) == len(fixture.PLAN)
            and [r.get("stage") for r in rows] == [name for name, _count, _files in fixture.PLAN],
            "all seven original ordered stage owners required")
    for row, (name, count, _files) in zip(rows, fixture.PLAN, strict=True):
        require(row.get("status") == ("INTERRUPTED_NOT_ADMITTED" if name == "interruption" else "ADMITTED")
                and type(row.get("native_calls")) is int and row["native_calls"] == count
                and row.get("native_calls_reconciled") is True,
                "original closure stage was truncated or promoted")


def admit_closure(path, pin, baseline, worker_path, worker_pin, captures):
    """Reconcile retained original owners and backing bytes; never execute or write."""
    from experiments.hia_compiler_object_closure import run as fixture
    from experiments.hia_compiler_modules_v9_generations import run as generation
    from experiments.hia_compiler_modules_v9_worker import build
    from .hia_agent_assembly import assemble_program, render_assembly
    from .hia_module_compiler_v9_generation_producer import require_checkout

    path = canonical_external_directory(str(path))
    require(module._digest(pin) and module._digest(worker_pin), "exact completed closure and Worker pins required")
    result_raw = captures.take(path / "result.json", pin, 65536)
    result = module._decode(result_raw)
    require(type(result) is dict and set(result) == {"schema", "profile", "status", "owner",
        "report_sha256", "completed_native_calls", "object_derived_compiler_calls",
        "public_resource_exports_enabled", "production_activated"}
        and result["schema"] == fixture.SCHEMA and result["profile"] == fixture.PROFILE
        and result["status"] == "COMPLETE_COMPILER_OBJECT_CLOSURE_PASS"
        and type(result["completed_native_calls"]) is int and result["completed_native_calls"] == 34
        and type(result["object_derived_compiler_calls"]) is int and result["object_derived_compiler_calls"] == 11
        and result["public_resource_exports_enabled"] is False and result["production_activated"] is False,
        "closed whole original object qualification required")
    generation.validate_owner(result["owner"], seconds=180)
    raw_owner = captures.take(path / "controller-owner.json", result["owner"]["receipt_sha256"], LIMIT)
    require(same(module._decode(raw_owner), {k: v for k, v in result["owner"].items()
            if k not in ("receipt_sha256", "supervisor_returncode")}), "outer original owner changed")
    require(captures.take(path / "controller.stderr.raw", maximum=LIMIT) == b"", "outer owner stderr differs")
    report_raw = captures.take(path / "report.json", result["report_sha256"], LIMIT)
    report = module._decode(report_raw)
    check_closure_counts(report)
    require_checkout(report["source"])
    require(baseline.proof["head"] == report["source"]["head"], "fresh baseline and closure sources differ")
    source_raw, _sources = module.capture_sources()
    require(report["source_map_sha256"] == digest(source_raw)
            and captures.take(path / "source-before.json", maximum=LIMIT) == source_raw
            and captures.take(path / "source-after.json", maximum=LIMIT) == source_raw,
            "current closure source roster differs")

    inputs_raw = captures.take(path / "inputs.json", report["inputs_sha256"], LIMIT)
    inputs = module._decode(inputs_raw)
    require(type(inputs) is dict and set(inputs) == {"schema", "profile", "source", "source_map_sha256",
        "module_manifest", "module_manifest_sha256", "worker", "object_binding", "files"}
        and inputs["schema"] == fixture.SCHEMA and inputs["profile"] == fixture.PROFILE
        and same(inputs["source"], report["source"]) and inputs["source_map_sha256"] == digest(source_raw)
        and inputs["module_manifest"] == str(baseline.base_path.parent / "module-manifest.json")
        and inputs["module_manifest_sha256"] == baseline.sha256
        and same(inputs["worker"], report["worker"]) and same(inputs["object_binding"], report["object_binding"])
        and set(inputs["files"]) == {"reference.image.bin", "complete-compiler.o", "complete-flat.hepta",
            "complete-object.hepta", "sample.hepta", "packer.hepta"}, "closed original closure input binding differs")
    seeds = {name: captures.take(path / "inputs" / name, pin, LIMIT) for name, pin in inputs["files"].items()}
    require(digest(seeds["reference.image.bin"]) == module.COLD_IMAGE_SHA
            and digest(seeds["complete-flat.hepta"]) == module.SOURCE_SHA
            and seeds["sample.hepta"] == captures.take(ROOT / "examples/hia_bootstrap/bytesum.hepta", maximum=LIMIT)
            and seeds["packer.hepta"] == captures.take(ROOT / fixture.PACKER_SOURCE, maximum=LIMIT),
            "fixed original compiler or fixture source differs")
    program = assemble_program(seeds["complete-flat.hepta"])
    require(seeds["complete-object.hepta"] ==
            render_assembly({**program.as_dict(), "exports": list(fixture.EXPORTS)}).encode(),
            "complete object source omitted or changed compiler bodies")
    old_producer = module.ModuleV9Producer(inputs["module_manifest"], baseline.sha256)
    obj, worker = fixture.admit_worker(Path(worker_path), worker_pin, baseline, old_producer, program, captures, module)
    require(obj == seeds["complete-compiler.o"] and same(worker, inputs["worker"]), "original Worker object changed")
    image, binding = fixture.bind_object(obj, seeds["reference.image.bin"])
    require(digest(image) == OBJECT_IMAGE_SHA, "fixed object-derived compiler image differs")
    require(same(binding, inputs["object_binding"]), "complete object authority or body binding differs")

    products, buffers, admitted = {}, {}, {}
    for row, (name, _count, _files) in zip(report["stages"], fixture.PLAN, strict=True):
        folder = path / name
        products[name] = fixture.load_prior(path, name, row["admission_sha256"], captures, digest(inputs_raw))
        admission = module._decode(captures.take(folder / "admission.json", row["admission_sha256"], LIMIT))
        require(same(admission["owner"], row["owner"]) and same(admission["artifacts"], row["artifacts"]),
                "stage summary differs from original admission")
        request_raw = captures.take(folder / "request.json", admission["request_sha256"], 65536)
        request = module._decode(request_raw)
        require(same(request["prior"], admitted), "closed predecessor order changed")
        require(captures.take(folder / "child.stderr.raw", maximum=LIMIT) == b"", "stage stderr differs")
        native = module._decode(captures.take(folder /
            ("interrupted-call.json" if name == "interruption" else "native-result.json"),
            admission["native_sha256"], LIMIT))
        require(native["request_sha256"] == digest(request_raw), "native stage request changed")
        buffers[name] = fixture.reconcile_stage(folder, native, name, seeds, products,
            build, module, captures.selection, captures, publish_products=False)
        if name == "object-1":
            left, right = buffers["interruption"]["complete-object"], buffers[name]["complete-object-candidate"]
            require(left[1:] == right[1:] and left[0]["core_u32"] == right[0]["core_u32"],
                    "actual interrupted compiler and fresh recovery differ")
        admitted[name] = row["admission_sha256"]
    require(products["pack-initial"]["object.image.bin"] == image
            and products["pack-successor"]["object.image.bin"] == image
            and products["object-1"]["compiler.o"] == obj and products["object-2"]["compiler.o"] == obj,
            "installed compiler must be actual complete regenerated output")
    baseline.check()
    captures.recheck()
    lineage = {"closure_result_sha256": digest(result_raw), "closure_report_sha256": digest(report_raw),
        "closure_inputs_sha256": digest(inputs_raw), "source": deepcopy(report["source"]),
        "closure_directory": str(path), "worker_report": str(worker_path), "worker_report_sha256": worker_pin,
        "worker": deepcopy(worker), "object_binding": deepcopy(binding),
        "selected_object_stage": "object-1", "selected_image_stage": "pack-successor",
        "selected_image_sha256": digest(image), "construction_native_calls": 34}
    return obj, image, lineage


def cli_layout(frontend, compiler):
    """Independent whole-image comparison only; the HIA packer produces delivery."""
    from tools.generate_hia_core_json_cli import template
    prefix, holes = template()
    expected = bytearray(prefix + frontend + compiler)
    require(len(expected) <= LIMIT, "complete CLI composition exceeds its original bound")
    struct.pack_into("<QQ", expected, 96, len(expected), len(expected))
    struct.pack_into("<I", expected, holes["profile"], 1)
    struct.pack_into("<i", expected, holes["frontend"], len(prefix) - holes["frontend"] - 4)
    struct.pack_into("<i", expected, holes["compiler"], len(prefix) + len(frontend) - holes["compiler"] - 4)
    return bytes(expected)


def check_owned_request(folder, receipt_name, stdio_prefix, owner, command_tail, seconds, captures):
    """Bind the original supervisor request to this exact caller and operation."""
    require(owner.get("schema") == "hepta.hia.selfhost-process-owner.v1"
            and module._digest(owner.get("request_sha256"))
            and module._digest(owner.get("implementation_sha256"))
            and owner.get("qualification_started") is True,
            "original owned invocation identity required")
    raw = captures.take(folder / (receipt_name + ".request.json"), owner["request_sha256"], 65536)
    request = module._decode(raw)
    require(type(request) is dict and set(request) == {"schema", "command", "cwd", "env", "stdout_path",
        "stderr_path", "receipt_path", "parent_pid", "started_ns", "deadline_ns", "qualification_seconds",
        "cleanup_seconds", "implementation_sha256"}, "closed original supervisor request required")
    command = request["command"]
    from experiments.hia_compiler_modules_v9_generations import run as generation
    implementation = captures.take(ROOT / "tools/hia_selfhost_process_owner.py",
                                   maximum=module.SOURCE_FILE_LIMIT)
    require(request["schema"] == owner["schema"]
        and request["implementation_sha256"] == owner["implementation_sha256"] == digest(implementation)
        and type(command) is list and len(command) == len(command_tail) + 1
        and all(type(part) is str and part and chr(0) not in part for part in command)
        and Path(command[0]).is_absolute() and command[1:] == command_tail
        and request["cwd"] == str(folder) and same(request["env"], generation.CLEAN_ENV)
        and request["stdout_path"] == str(folder / (stdio_prefix + ".stdout.raw"))
        and request["stderr_path"] == str(folder / (stdio_prefix + ".stderr.raw"))
        and request["receipt_path"] == str(folder / receipt_name)
        and type(request["parent_pid"]) is int and request["parent_pid"] > 0
        and type(owner.get("parent_pid")) is int
        and request["parent_pid"] == owner.get("parent_pid")
        and type(request["started_ns"]) is int and request["started_ns"] > 0
        and type(request["deadline_ns"]) is int
        and request["deadline_ns"] - request["started_ns"] == seconds * 1000000000
        and type(request["qualification_seconds"]) is int and request["qualification_seconds"] == seconds
        and type(request["cleanup_seconds"]) is int and request["cleanup_seconds"] == 3,
        "retained owner belongs to another command, source implementation, caller, path or original budget")
    return request


def check_native_build(files, lineage, baseline, captures, *, interrupted=False):
    from experiments.hia_compiler_modules_v9_generations import run as generation
    from experiments.hia_compiler_modules_v9_worker import build
    from tools.generate_hia_core_json_cli import MAGIC
    proof = module._decode(files["build-observations.json"])
    request_raw, native_raw, owner_raw = (files[n] for n in ("build-request.json", "build-native.json", "build-owner.json"))
    request, native = module._decode(request_raw), module._decode(native_raw)
    require(type(proof) is dict and set(proof) == {"schema", "profile", "source", "source_map_sha256", "lineage",
        "native_directory", "request_sha256", "native_sha256", "owner", "interrupted", "native_calls"}
        and proof["schema"] == BUILD_SCHEMA and proof["profile"] == PROFILE
        and same(proof["lineage"], lineage) and proof["source"] == lineage["source"]
        and proof["source_map_sha256"] == digest(files["source-map.json"])
        and proof["request_sha256"] == digest(request_raw) and proof["native_sha256"] == digest(native_raw)
        and proof["interrupted"] is interrupted and proof["native_calls"] == 3,
        "closed complete-object installation observation differs")
    generation.validate_owner(proof["owner"], interrupted=interrupted)
    require(digest(owner_raw) == proof["owner"]["receipt_sha256"]
        and same(module._decode(owner_raw), {k: v for k, v in proof["owner"].items()
            if k not in ("receipt_sha256", "supervisor_returncode")}), "original installation owner differs")
    folder = canonical_external_directory(proof["native_directory"])
    check_owned_request(folder, "owner.json", "child", proof["owner"],
        ["-I", "-S", "-B", str(ROOT / "experiments/hia_compiler_object_closure/build_worker_installation.py"),
         "--output", str(folder), "--child", "--request-sha256", digest(request_raw)], 20, captures)
    for name, original in (("build-request.json", "request.json"), ("build-native.json",
            "interrupted-native.json" if interrupted else "native-result.json"), ("build-owner.json", "owner.json")):
        require(captures.take(folder / original, maximum=LIMIT) == files[name], "original installation file was replaced")
    require(captures.take(folder / "child.stderr.raw", maximum=LIMIT) == b"", "installation stderr is not empty")
    expected_request_keys = {"schema", "profile", "source", "source_map_sha256", "baseline_manifest",
        "baseline_manifest_sha256", "lineage", "inputs", "interrupted"}
    require(type(request) is dict and set(request) == expected_request_keys and request["schema"] == BUILD_SCHEMA
        and request["profile"] == PROFILE and request["source"] == lineage["source"]
        and request["source_map_sha256"] == digest(files["source-map.json"])
        and request["baseline_manifest"] == str(baseline.base_path.parent / "module-manifest.json")
        and request["baseline_manifest_sha256"] == baseline.sha256 and same(request["lineage"], lineage)
        and request["interrupted"] is interrupted, "closed installation request differs")
    expected_inputs = {"object-compiler.image.bin": files["object-compiler.image.bin"],
        **{role + ".hepta": captures.take(ROOT / source, maximum=LIMIT) for role, source in SOURCE_ROLES}}
    require(set(request["inputs"]) == set(expected_inputs), "installation input inventory differs")
    for name, raw in expected_inputs.items():
        require(captures.take(folder / name, request["inputs"][name], LIMIT) == raw, "installation input differs")
    require(type(native) is dict and set(native) ==
        {"schema", "profile", "request_sha256", "native_calls", "observations", "product_admitted", "interrupted"}
        and native["schema"] == BUILD_SCHEMA and native["profile"] == PROFILE
        and native["request_sha256"] == digest(request_raw) and native["native_calls"] == 3
        and native["product_admitted"] is False and native["interrupted"] is interrupted
        and type(native["observations"]) is list and [row["name"] for row in native["observations"]] == list(CALLS),
        "whole ordered three-call native construction required")
    build.reconcile_calls(folder, native["observations"], captures.selection)
    frontend, compiler, packer = (files[n] for n in
        ("frontend.image.bin", "object-compiler.image.bin", "cli-packer.image.bin"))
    frame = struct.pack("<4Q", MAGIC, len(frontend), len(compiler), 1) + frontend + compiler
    expected = ((compiler, expected_inputs["frontend.hepta"], frontend),
                (compiler, expected_inputs["cli-packer.hepta"], packer),
                (packer, frame, cli_layout(frontend, compiler)))
    require(len(frame) <= LIMIT, "original CLI frame capacity exceeded")
    for row, (image, source, product) in zip(native["observations"], expected, strict=True):
        module.check_classic_call(row, row["name"], digest(image), digest(source))
        require(type(row.get("native_started_ns")) is int and type(row.get("native_finished_ns")) is int
                and row["native_finished_ns"] >= row["native_started_ns"], "actual native call interval absent")
        before = module._decode(captures.take(folder / ("invoke-" + row["name"] + ".request.json"), maximum=65536))
        require(same(before, {"name": row["name"], "image_sha256": digest(image), "source_sha256": digest(source),
            "source_bytes": len(source), "output_bytes": LIMIT, "workspace_bytes": LIMIT,
            "output_initial_sha256": digest(b"\xa5" * LIMIT), "workspace_initial_sha256": digest(bytes(LIMIT)),
            "slot_abi": False}), "pre-entry source, image or initialized buffers differ")
        require(captures.take(folder / ("case-" + row["name"] + ".source.bin"), maximum=LIMIT) == source,
                "original native input source differs")
        require(same(module._decode(captures.take(folder / ("invoke-" + row["name"] + ".observation.json"),
                maximum=65536)), row), "original native call observation differs")
        out = captures.take(folder / row["output_storage"], maximum=LIMIT + 32)[16:-16]
        require(row["core_u32"] == len(product) and out == product + b"\xa5" * (LIMIT - len(product)),
                "native construction did not return the entire selected product and untouched tail")
        captures.take(folder / row["workspace_storage"], maximum=LIMIT + 32)
    require(frontend == captures.take(baseline.base_path.parent / "frontend.image.bin", maximum=LIMIT)
            and packer == captures.take(baseline.base_path.parent / "cli-packer.image.bin", maximum=LIMIT),
            "actual object compiler produced different frontend or HIA packer bytes")
    require(files["hia-core-json"] == cli_layout(frontend, compiler), "selected executable composition differs")
    if interrupted:
        require(not (folder / "hia-core-json").exists() and not (folder / "native-result.json").exists(),
                "interrupted construction published a selectable product")
    return proof


def check_controller_binding(files, lineage, binding, captures):
    """The selectable marker requires the original outer owner to have finished."""
    from experiments.hia_compiler_modules_v9_generations import run as generation
    require(type(binding) is dict and set(binding) == {"directory", "owner", "report_sha256"}
            and module._digest(binding["report_sha256"]),
            "closed completed installation controller binding required")
    generation.validate_owner(binding["owner"], seconds=180)
    folder = canonical_external_directory(binding["directory"])
    native_request = module._decode(files["build-request.json"])
    check_owned_request(folder, "controller-owner.json", "controller", binding["owner"],
        ["-I", "-S", "-B", str(ROOT / "experiments/hia_compiler_object_closure/build_worker_installation.py"),
         "--expected-head", lineage["source"]["head"],
         "--module-manifest", native_request["baseline_manifest"],
         "--module-manifest-sha256", native_request["baseline_manifest_sha256"],
         "--closure-root", lineage["closure_directory"],
         "--closure-result-sha256", lineage["closure_result_sha256"],
         "--worker-report", lineage["worker_report"], "--worker-report-sha256", lineage["worker_report_sha256"],
         "--output", str(folder), "--controller"], 180, captures)
    native_owner = module._decode(files["build-observations.json"])["owner"]
    require(type(binding["owner"].get("qualification_pid")) is int
            and binding["owner"]["qualification_pid"] > 0
            and native_owner.get("parent_pid") == binding["owner"]["qualification_pid"],
            "native construction was not called by this completed controller")
    owner_raw = captures.take(folder / "controller-owner.json", binding["owner"]["receipt_sha256"], LIMIT)
    require(same(module._decode(owner_raw), {k: v for k, v in binding["owner"].items()
        if k not in ("receipt_sha256", "supervisor_returncode")}), "original outer installation owner changed")
    require(captures.take(folder / "controller.stderr.raw", maximum=LIMIT) == b"",
            "outer installation controller stderr differs")
    report = module._decode(captures.take(folder / "report.json", binding["report_sha256"], LIMIT))
    require(type(report) is dict and set(report) == {"schema", "profile", "status", "native_calls",
        "production_activated", "public_resource_exports_enabled", "owner", "lineage",
        "original_owned_storage_reconciled_after_ECHILD", "installed", "prepared_files"}
        and report["schema"] == BUILD_SCHEMA and report["profile"] == PROFILE
        and report["status"] == "COMPLETE_OBJECT_COMPILER_WORKER_INSTALLATION_PREPARED"
        and type(report["native_calls"]) is int and report["native_calls"] == 3
        and report["production_activated"] is False and report["public_resource_exports_enabled"] is False
        and report["original_owned_storage_reconciled_after_ECHILD"] is True and report["installed"] is False
        and same(report["lineage"], lineage)
        and same(report["owner"], module._decode(files["build-observations.json"])["owner"])
        and type(report["prepared_files"]) is dict and set(report["prepared_files"]) == set(FILES),
        "whole completed controller construction required before publication")
    for name in FILES:
        raw = files[name]
        require(same(report["prepared_files"][name], {"bytes": len(raw), "sha256": digest(raw)})
                and captures.take(folder / "prepared-files" / name, maximum=LIMIT) == raw,
                "completed controller retained file differs: " + name)
    return report


class CompleteObjectSelection:
    def __init__(self, path, expected_sha256):
        from .hia_module_compiler_v9_generation_producer import require_checkout
        path = Path(path)
        require(path.is_absolute() and path.resolve(strict=True) == path
                and path.name == MANIFEST_NAME and path.parent.name == "installation-files",
                "only a complete explicit installation manifest is selectable")
        require(module._digest(expected_sha256), "exact complete-object manifest pin required")
        manifest = module._read(path, module.MANIFEST_LIMIT)
        require(digest(manifest.raw) == expected_sha256, "installation differs from administrator pin")
        value = module._decode(manifest.raw)
        require(type(value) is dict and set(value) == MANIFEST_KEYS and value["schema"] == SCHEMA
            and value["profile"] == PROFILE and value["target"] == module.TARGET
            and value["qualification"] == "development" and same(value["scope"], scope())
            and type(value["files"]) is dict and set(value["files"]) == set(FILES)
            and all(module._digest(value[k]) for k in ("source_map_sha256", "baseline_module_manifest_sha256",
                "closure_result_sha256", "worker_report_sha256", "compiler_manifest_sha256")),
            "closed complete-object private development installation required")
        self.baseline = module.ModuleV9Selection(value["baseline_module_manifest"], value["baseline_module_manifest_sha256"])
        self.captures = Captures()
        self.snapshots = [(manifest, module.MANIFEST_LIMIT)]
        files = {}
        for name in FILES:
            item = module._read(path.parent / name, LIMIT)
            require(same(value["files"][name], {"bytes": len(item.raw), "sha256": digest(item.raw)}),
                    "retained installation artifact differs: " + name)
            files[name] = item.raw
            self.snapshots.append((item, LIMIT))
        source_raw, originals = module.capture_sources()
        require(files["source-map.json"] == source_raw and value["source_map_sha256"] == digest(source_raw),
                "complete producer, builder and observer source closure differs")
        self.snapshots.extend((item, module.SOURCE_FILE_LIMIT) for item in originals)
        obj, image, self.lineage = admit_closure(value["closure_root"], value["closure_result_sha256"],
            self.baseline, Path(value["worker_report"]), value["worker_report_sha256"], self.captures)
        require(files["complete-compiler.o"] == obj and files["object-compiler.image.bin"] == image,
                "installation substituted a reference or partial compiler")
        self.proof = check_native_build(files, self.lineage, self.baseline, self.captures)
        check_controller_binding(files, self.lineage, value["controller"], self.captures)
        self.checkout = deepcopy(self.lineage["source"])
        require_checkout(self.checkout)
        self.base_path = path.parent / "compiler-manifest.json"
        self.base = _Selection(self.base_path, value["compiler_manifest_sha256"])
        legacy = self.base.value
        require(legacy["executable_sha256"] == digest(files["hia-core-json"])
            and legacy["compiler_sha256"] == digest(image)
            and legacy["frontend_sha256"] == digest(files["frontend.image.bin"])
            and legacy["packer_sha256"] == digest(files["cli-packer.image.bin"])
            and legacy["cold_report_sha256"] is None,
            "selected executable provenance is not the actual object-derived composition")
        self.value, self.sha256 = value, expected_sha256
        self._preimage = wire({"value": value, "lineage": self.lineage, "proof": self.proof, "checkout": self.checkout})
        self.check()

    def check(self):
        from .hia_module_compiler_v9_generation_producer import require_checkout
        require_checkout(self.checkout)
        require(wire({"value": self.value, "lineage": self.lineage, "proof": self.proof,
                      "checkout": self.checkout}) == self._preimage, "complete-object metadata changed during use")
        self.baseline.check()
        self.base.check()
        for item, maximum in self.snapshots:
            require(module._read(item.path, maximum) == item, "complete-object installation source or inode changed")
        self.captures.recheck()

    def _identity_fields(self):
        return deepcopy({"schema": SCHEMA, "profile": PROFILE, "manifest_sha256": self.sha256,
            "source_map_sha256": self.value["source_map_sha256"], "compiler_source_sha256": module.SOURCE_SHA,
            "baseline_module_manifest_sha256": self.baseline.sha256,
            "qualification": "development", "scope": scope(), "complete_object_lineage": self.lineage})

    def identity(self):
        self.check()
        return self._identity_fields()


class CompleteObjectProducer(module.ModuleV9Producer):
    def __init__(self, manifest, manifest_sha256):
        self.module_selection = CompleteObjectSelection(manifest, manifest_sha256)
        module.SelfhostProducer.__init__(self, self.module_selection.base_path,
                                        self.module_selection.value["compiler_manifest_sha256"])


@contextmanager
def complete_object_compiler_scope(manifest, manifest_sha256):
    require(COMPILER_PRODUCER.get() is None, "another compiler producer is selected")
    producer = CompleteObjectProducer(manifest, manifest_sha256)
    token = COMPILER_PRODUCER.set(producer)
    try:
        yield producer
    finally:
        COMPILER_PRODUCER.reset(token)
