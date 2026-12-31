"""Build an explicit native Store component from retained B3 and current sources.

This development profile does not accept or fabricate a cold campaign. The
unchanged original Store plan, all four modules and three direct runtime tests
are retained. Whole Worker and public-provider authority stay false.
"""
from __future__ import annotations

import argparse
import ast
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback
import unittest

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_author
from experiments.hia_native_worker_read_recovery_v1.compile_programs import B3_BYTES, B3_SHA256

HERE = Path(__file__).resolve().parent
PROFILE = "retained-B3-v95-source-store-development-v1"
INPUT_SCHEMA = "hepta.hia.current-retained-read-store-inputs.v1"
PLAN = "examples/hia_bootstrap/agent_store/build-plan.json"
PLAN_PIN = {"bytes": 27864, "sha256": "1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d"}
EXPECTED_ROOT = "133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e"
DIRECT_TESTS = (
    "test_initializer_refuses_existing_names_without_creating_a_stage",
    "test_direct_native_cli",
    "test_direct_migration_batch",
)
COMPANIONS = ("initializer", "batch", "cost_sequence")
FALSE_BOUNDARIES = (
    "cold_qualified", "native_store_engine_qualified", "whole_worker_release_qualified",
    "ordinary_mcp_worker_qualified", "subject_publication_authorized",
    "installed_worker_qualified", "release_or_recovery_qualified",
)
CAPACITY = 1 << 20
LIMITS = {"address_bytes": 256 << 20, "core_dumpable": False, "cpu_seconds": 10,
          "output_capacity": CAPACITY, "stack_bytes": 8 << 20, "workspace_bytes": CAPACITY}
EXPECTED_INPUTS = [
  "docs/HIA_NATIVE_STORE_CURRENT.md",
  "docs/HIA_NATIVE_STORE_V95_COMPILER.md",
  "docs/HIA_NATIVE_STORE_V95_SOURCE_IDENTITY.json",
  "examples/hia_bootstrap/agent_store/artifact_capture.hepta",
  "examples/hia_bootstrap/agent_store/binding_capture.hepta",
  "examples/hia_bootstrap/agent_store/build-plan.json",
  "examples/hia_bootstrap/agent_store/bundle_packer.hepta",
  "examples/hia_bootstrap/agent_store/collector.hepta",
  "examples/hia_bootstrap/agent_store/controller.hepta",
  "examples/hia_bootstrap/agent_store/copier.hepta",
  "examples/hia_bootstrap/agent_store/current_and_cost_history.hepta",
  "examples/hia_bootstrap/agent_store/current_insert_sequence.hepta",
  "examples/hia_bootstrap/agent_store/current_update.hepta",
  "examples/hia_bootstrap/agent_store/frontend.hepta",
  "examples/hia_bootstrap/agent_store/insert.hepta",
  "examples/hia_bootstrap/agent_store/json_hub.hepta",
  "examples/hia_bootstrap/agent_store/loader.hepta",
  "examples/hia_bootstrap/agent_store/namespace_init.hepta",
  "examples/hia_bootstrap/agent_store/namespace_init_packer.hepta",
  "examples/hia_bootstrap/agent_store/namespace_opener.hepta",
  "examples/hia_bootstrap/agent_store/owner.hepta",
  "examples/hia_bootstrap/agent_store/packer.hepta",
  "examples/hia_bootstrap/agent_store/producer.hepta",
  "examples/hia_bootstrap/agent_store/query_coprocessor.hepta",
  "examples/hia_bootstrap/agent_store/rowid.hepta",
  "examples/hia_bootstrap/agent_store/rowset.hepta",
  "examples/hia_bootstrap/agent_store/sequence.hepta",
  "examples/hia_bootstrap/agent_store/stager.hepta",
  "examples/hia_bootstrap/agent_store/unique.hepta",
  "examples/hia_bootstrap/agent_store/update_format.hepta",
  "examples/hia_bootstrap/agent_store/update_math.hepta",
  "examples/hia_bootstrap/agent_store/view_builder.hepta",
  "examples/hia_bootstrap/agent_store/word_filter.hepta",
  "examples/hia_bootstrap/agent_store/writer.hepta",
  "examples/hia_bootstrap/agent_store_compiler_v95.hepta",
  "examples/hia_bootstrap/agent_transaction_producer.hepta",
  "examples/hia_bootstrap/agent_transaction_stager.hepta",
  "examples/hia_bootstrap/agent_transaction_stager_packer.hepta",
  "examples/hia_bootstrap/agent_transaction_writer.hepta",
  "examples/hia_bootstrap/agent_transaction_writer_packer.hepta",
  "examples/hia_bootstrap/elf_embed_image.hepta",
  "examples/hia_bootstrap/elf_static_linker.hepta",
  "examples/hia_bootstrap/sqlite_agent_cost_sequence.hepta",
  "examples/hia_bootstrap/sqlite_component_adapters.hepta",
  "experiments/hia_compiler_modules_v5_workspace/compile_workspace.py",
  "experiments/hia_compiler_modules_v5_workspace/owner_selection.py",
  "experiments/hia_compiler_owners_modular/cold_chain_inputs.py",
  "tests/test_hia_agent_store_runtime.py",
  "tests/test_hia_native_store_source.py",
  "tests/test_hia_store_v95_compiler.py",
  "tools/build_hia_agent_batch_commit.py",
  "tools/build_hia_agent_store.py",
  "tools/build_hia_agent_store_cost_sequence.py",
  "tools/hia_agent_store_init_syscalls.S",
  "tools/hia_agent_store_syscalls.S",
  "tools/hia_agent_transaction_stager_syscalls.S",
  "tools/hia_agent_transaction_writer_syscalls.S",
  "tools/hia_native_adapter_binding.py",
  "tools/hia_native_store_build_support.py",
  "tools/hia_native_store_contract.py",
  "tools/hia_selfhost_child.py",
  "tools/hia_sqlite_component_input.S",
  "tools/hia_sqlite_component_start.S",
  "tools/hia_store_v95_compiler.py",
  "tools/qualify_hia_native_store.py",
  "tools/qualify_hia_selfhost.py",
  "tools/qualify_hia_selfhost_cli.py",
  "tools/rebase_hia_agent_store_plan.py",
  "tools/run_hia_unittest_gate.py"
]


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return current_author.json_bytes(value)


def save(path, raw, mode=0o600):
    with Path(path).open("xb") as stream:
        stream.write(raw)
    Path(path).chmod(mode)


def admit_inputs(value, baseline):
    require(type(value) is dict and value.get("schema") == INPUT_SCHEMA
            and value.get("profile") == PROFILE and value.get("core") == baseline["core"]
            and set(value.get("current_files", {})) == set(EXPECTED_INPUTS)
            and value.get("original_plan") == {"path": PLAN, **PLAN_PIN}
            and type(value.get("original_units")) is int and value["original_units"] == 26
            and type(value.get("original_modules")) is int and value["original_modules"] == 4
            and value.get("original_direct_tests") == list(DIRECT_TESTS)
            and value.get("required_companions") == list(COMPANIONS)
            and value.get("historical_compiler_binary_input") is False
            and all(value.get(name) is False for name in FALSE_BOUNDARIES),
            "explicit development Store inventory or qualification scope differs")
    require(all(value["current_files"][name] == baseline["core_files"].get(name)
                for name in EXPECTED_INPUTS), "Store input is outside the exact current Core tree")


def admit_plan(raw):
    require(admission.pin(raw) == PLAN_PIN, "original complete Store plan bytes differ")
    plan = json.loads(raw, object_pairs_hook=admission.unique_object)
    require(plan.get("schema") == "hepta.hia.agent-store-build-plan.v1"
            and len(plan.get("units", {})) == 26 and len(plan.get("modules", [])) == 4
            and [row["role"] for row in plan["modules"]] == [0, 1, 2, 3]
            and plan.get("expected_root_sha256") == EXPECTED_ROOT,
            "original Store role inventory differs")
    return plan


def validate_call(receipt, source, image, compiler, runner):
    """Bind each native invocation to its actual captured predecessor."""
    require(type(receipt) is dict and 0 < len(image) <= CAPACITY
            and receipt.get("artifact_sha256") == digest(compiler)
            and receipt.get("image_sha256") == digest(compiler)
            and receipt.get("format") == "flat-x86-64"
            and receipt.get("runner_sha256") == runner
            and receipt.get("status") == "returned"
            and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
            and type(receipt.get("core_u32")) is int and receipt["core_u32"] == len(image)
            and type(receipt.get("result_u64")) is int and receipt["result_u64"] == len(image)
            and receipt.get("return_encoding") == "zero-extended-u32"
            and receipt.get("source_unchanged") is True
            and receipt.get("forbidden_compiler_modules_loaded") == []
            and type(receipt.get("limits")) is dict
            and receipt["limits"] == LIMITS
            and all(type(receipt["limits"][key]) is type(value) for key, value in LIMITS.items())
            and type(receipt.get("input_bytes")) is int and receipt["input_bytes"] == len(source)
            and receipt.get("input_sha256") == receipt.get("source_sha256") == digest(source)
            and type(receipt.get("produced_bytes")) is int and receipt["produced_bytes"] == len(image)
            and receipt.get("produced_sha256") == digest(image)
            and type(receipt.get("wall_elapsed_ns")) is int and receipt["wall_elapsed_ns"] > 0,
            "native Store call differs from its captured predecessor/source/output/limits")


class NativeStages:
    def __init__(self, compiler, raw, runner):
        self.runner = runner
        self.images = {Path(compiler): raw}
        self.retained = {Path(compiler): raw}
        self.calls = []
        self.attempts = []
        self.mapped = []

    def compile(self, directory, label, compiler, source, *, output_extension=".image.bin"):
        directory, compiler = Path(directory), Path(compiler)
        require(type(label) is str and label and all(c.isascii() and (c.isalnum() or c in "-_") for c in label)
                and output_extension in (".image.bin", ".elf", ".bundle.bin"),
                "native stage name or output role differs")
        require(compiler in self.images, "unadmitted predecessor image")
        predecessor = admission.read_regular(compiler, max_bytes=CAPACITY)
        require(predecessor == self.images[compiler], "native predecessor changed")
        # Original helper: unchanged 20-second wall, 10-second CPU, 1 MiB
        # output/workspace and complete original request/response retention.
        from tools.qualify_hia_selfhost import compile_stage
        attempt = {"case": label, "directory": str(directory), "predecessor": admission.pin(predecessor),
                   "source": admission.pin(source), "verified": False}
        self.attempts.append(attempt)
        try:
            path, receipt = compile_stage(directory, label, compiler, source,
                                          output_extension=output_extension)
        except BaseException as exc:
            attempt["error"] = repr(exc)
            raise
        image = admission.read_regular(path, max_bytes=CAPACITY)
        validate_call(receipt, source, image, predecessor, self.runner)
        suffixes = (".input.bin", ".output.bin", ".request.json", ".stdout.log",
                    ".stderr.log", ".receipt.json")
        retained = {suffix: admission.read_regular(directory / (label + suffix),
                    max_bytes=CAPACITY if suffix in (".input.bin", ".output.bin") else 65536)
                    for suffix in suffixes}
        request = json.loads(retained[".request.json"], object_pairs_hook=admission.unique_object)
        saved = json.loads(retained[".receipt.json"], object_pairs_hook=admission.unique_object)
        child = json.loads(retained[".stdout.log"], object_pairs_hook=admission.unique_object)
        expected = {"format": "flat-x86-64", "image": str(compiler),
                    "image_sha256": digest(predecessor),
                    "source": str(directory / (label + ".input.bin")),
                    "source_sha256": digest(source), "capacity": CAPACITY,
                    "workspace_size": CAPACITY, "workspace_fill": 0,
                    "output": str(directory / (label + ".output.bin"))}
        additions = {"case", "input_sha256", "input_bytes", "artifact_sha256", "format",
                     "runner_sha256", "wall_elapsed_ns", "produced_image", "produced_bytes",
                     "produced_sha256"}
        complete_output = retained[".output.bin"]
        require(type(child) is dict and type(saved) is dict
                and saved == receipt and set(receipt) == set(child) | additions
                and all(receipt.get(name) == value for name, value in child.items())
                and request == expected and receipt["case"] == label
                and path == directory / (label + output_extension)
                and receipt["produced_image"] == str(path)
                and retained[".input.bin"] == source and retained[".stderr.log"] == b""
                and len(complete_output) == CAPACITY
                and digest(complete_output) == receipt.get("output_sha256")
                and complete_output[:len(image)] == image
                and complete_output[len(image):] == b"\xa5" * (CAPACITY - len(image)),
                "full original native Store request or output relation differs")
        self.retained.update({directory / (label + suffix): data for suffix, data in retained.items()})
        self.retained[path] = image
        self.images[path] = image
        self.calls.append({"case": label, "predecessor": admission.pin(predecessor),
            "source": admission.pin(source), "image": admission.pin(image),
            "members": {label + suffix: admission.pin(data) for suffix, data in retained.items()},
            "receipt": receipt, "original_wall_limit_seconds": 20})
        attempt.update(verified=True, image=admission.pin(image))
        return path, receipt

    def native(self, path):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        path = Path(path)
        require(path in self.images and admission.read_regular(path) == self.images[path],
                "mapped native Store image differs")
        image = NativeHiaJsonImage(self.images[path], digest(self.images[path]))
        self.mapped.append((image, self.images[path]))
        return image

    def recheck(self):
        for path, raw in self.retained.items():
            require(admission.read_regular(path, max_bytes=max(CAPACITY, len(raw))) == raw,
                    "retained native stage changed: " + str(path))
        for image, raw in self.mapped:
            require(image._mapping[:] == raw, "mapped native Store body changed")

    def close(self):
        failures = []
        for image, _ in self.mapped:
            try:
                image._mapping.close()
            except BaseException as exc:
                failures.append(exc)
        if failures:
            raise admission.SourceRefused("native Store mappings could not all close: "
                                          + "; ".join(map(repr, failures))) from failures[0]


def compatibility(directory, compiler, source, stages):
    """Use the original four-stage checker with an explicitly retained B3 origin."""
    from tools import hia_store_v95_compiler as original
    from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
    from hepta.hia_agent_assembly import assemble_program
    original.source_identity(source)
    document = assemble_program(source).as_dict()
    structure = {"functions": len(document["functions"]),
                 "blocks": sum(len(fn["blocks"]) for fn in document["functions"]),
                 "operations": sum(len(block["ops"]) for fn in document["functions"]
                                   for block in fn["blocks"])}
    require(structure == original.STRUCTURE, "complete v95 compiler Core structure differs")
    directory.mkdir(mode=0o700)
    save(directory / "historical-source.hepta", source)
    predecessor = selection.capture_file(compiler, CAPACITY)
    rows, all_captures, images = [], [predecessor], []
    for generation in range(4):
        stages.compile(directory, "G" + str(generation), predecessor.path, source)
        row, predecessor, captures = original._stage(
            directory, generation, predecessor, source, stages.runner)
        rows.append(row)
        all_captures.extend(captures)
        images.append(predecessor.raw)
    require(images[1] == images[2] == images[3]
            and all(admission.pin(image) == {"bytes": original.SUCCESSOR_BYTES,
                        "sha256": original.SUCCESSOR_SHA256} for image in images[1:]),
            "three actual original-profile successors differ")
    for item in all_captures:
        item.recheck()
    report = {"schema": "hepta.hia.retained-B3-v95-source-development-lineage.v1",
        "profile": PROFILE, "source": original.source_identity(source),
        "source_structure": structure, "retained_B3": admission.pin(stages.images[Path(compiler)]),
        "generations": rows, "compiler_native_calls": 4,
        "historical_compiler_binary_input": False, "fresh_cold_campaign": None,
        "all_input_equivalence_proved": False, **{key: False for key in FALSE_BOUNDARIES}}
    save(directory / "LINEAGE.json", canonical(report))
    return predecessor.path, report


def engine(output, compiler, sources, plan, stages):
    from tools import build_hia_agent_store as original
    from tools.hia_native_adapter_binding import read_adapter_binding
    from tools.build_hia_agent_batch_commit import verify_placement
    from tools.qualify_hia_selfhost_cli import inspect_executable
    output.mkdir(mode=0o700)
    units = {label: original.PROGRAMS + row["source"] for label, row in plan["units"].items()}
    filters = {"word-filter": original.PROGRAMS + "word_filter.hepta",
               "bundle-packer": original.PROGRAMS + "bundle_packer.hepta"}
    binding = read_adapter_binding(sources[units["packer"]], sources[original.ADAPTER], calls=4)
    compiled = {}
    for label, name in {**filters, **units}.items():
        path, _ = stages.compile(output, label, compiler, sources[name])
        raw = stages.images[path]
        fixed = plan["units"].get(label, {})
        require("raw_sha256" not in fixed or digest(raw) == fixed["raw_sha256"],
                "original v95 Store raw output differs: " + label)
        compiled[label] = path
    relocator = stages.native(compiled["word-filter"])
    filtered = output / "filtered"
    filtered.mkdir(mode=0o700)
    images, counts = {}, {}
    for name, unit in plan["units"].items():
        if "id" not in unit:
            continue
        images[name], counts[name] = original.apply_filter(relocator, stages.images[compiled[name]], unit)
        save(filtered / (name + ".flat"), images[name])
        stages.retained[filtered / (name + ".flat")] = images[name]
    require(digest(stages.images[compiled["bundle-packer"]]) == plan["bundle_packer_sha256"],
            "original Store bundle packer differs")
    # Reuse the exact original helper body with an actual-call recorder.
    # No cold admission function is substituted.
    tree = ast.parse(sources["tools/build_hia_agent_store.py"])
    definitions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                   and node.name == "build_modules"]
    require(len(definitions) == 1, "original module builder is ambiguous")
    scope = {"compile_stage": stages.compile, "struct": struct, "sha256": sha256,
             "digest": digest, "write_new": save}
    exec(compile(ast.Module(body=definitions, type_ignores=[]),
                 "captured-original:tools/build_hia_agent_store.py", "exec"), scope)
    manifest = scope["build_modules"](output, plan["modules"], images, compiled["bundle-packer"])
    require(digest(manifest) == plan["expected_manifest_sha256"], "Store module manifest differs")
    save(output / "module-manifest.bin", manifest)
    stages.retained[output / "module-manifest.bin"] = manifest
    parts = {"loader": images["loader"], "owner": images["owner"],
             "manifest": manifest, "json": images["JSON_hub"]}
    packet = struct.pack("<8s4Q", b"HIA4PK01", *(len(part) for part in parts.values()))
    packet += b"".join(parts.values())
    path, receipt = stages.compile(output, "hia-agent-store", compiled["packer"], packet,
                                   output_extension=".elf")
    raw = stages.images[path]
    require(digest(raw) == plan["expected_root_sha256"], "original Store root differs")
    verify_placement(raw, binding, parts, instructions=tuple(original.ROOT_INSTRUCTIONS.values()))
    inspection = inspect_executable(raw)
    executable = output / "hia-agent-store"
    save(executable, raw, 0o500)
    return executable, {"image": admission.pin(raw), "inspection": inspection,
        "word_filter_calls": counts, "original_module_builder_ast": admission.pin(
            ast.dump(definitions[0], include_attributes=False).encode()),
        "module_manifest": admission.pin(manifest), "modules": {
            str(row["role"]): admission.pin(admission.read_regular(
                output / "module-root" / ("module-" + str(row["role"]) + ".bin")))
            for row in plan["modules"]}}


def companion(output, compiler, sources, stages, kind):
    from tools import build_hia_agent_batch_commit as original
    from tools.hia_native_adapter_binding import read_adapter_binding
    from tools.qualify_hia_selfhost_cli import inspect_executable
    name, magic, packer, adapter, symbols = original.VARIANTS[kind]
    units = {label: original.PARTS[label] for label in symbols}
    binding = read_adapter_binding(sources[packer], sources[adapter], calls=len(symbols))
    output.mkdir(mode=0o700)
    compiled = {}
    for label, path in {**units, "packer": packer}.items():
        compiled[label], _ = stages.compile(output, label, compiler, sources[path])
    parts = {label: stages.images[compiled[label]] for label in units}
    packet = magic + b"".join(struct.pack("<Q", len(raw)) for raw in parts.values())
    packet += b"".join(parts.values())
    path, _ = stages.compile(output, name, compiled["packer"], packet, output_extension=".elf")
    raw = stages.images[path]
    original.verify_placement(raw, binding, parts)
    inspect_executable(raw)
    executable = output / name
    save(executable, raw, 0o500)
    return executable


def cost_sequence(output, compiler, sources, stages):
    from tools import hia_native_store_build_support as original
    from tools import build_hia_agent_store_cost_sequence as cost
    output.mkdir(mode=0o700)
    compiled = {}
    for label, name in (("linker", original.STATIC_LINKER), ("embedder", original.EMBED_SOURCE),
                        ("adapter-templates", cost.COMPONENT_TEMPLATES)):
        compiled[label], _ = stages.compile(output, label, compiler, sources[name])
    embedder, templates = (stages.native(compiled[name]) for name in ("embedder", "adapter-templates"))
    objects = tuple(original.load_static_object(templates, cost.ADAPTER_ROLES[name], sources[name])
                    for name in (cost.START, cost.INPUT))
    for index, raw in enumerate(objects):
        save(output / ("adapter-" + str(index) + ".o"), raw)
    label = "sqlite-agent-cost-sequence"
    directory = output / label
    directory.mkdir(mode=0o700)
    source = sources["examples/hia_bootstrap/sqlite_agent_cost_sequence.hepta"]
    path, _ = stages.compile(directory, label, compiler, source)
    raw = stages.images[path]
    component = original.embed(directory, "component_image", label, raw, embedder)
    binary, receipt = original.link(directory, stages.images[compiled["linker"]], raw,
                                    (*objects, component), wire_magic=b"HIALNK01")
    original.verify_executable(binary, raw)
    executable = output / ("hia-" + label)
    save(executable, binary, 0o500)
    return executable, receipt

def run_direct_tests(selected, output):
    """Run all three original bodies and retain every real subprocess result."""
    from tests import test_hia_agent_store_runtime as tests
    from tools.qualify_hia_native_store import runtime_suite
    from tools.run_hia_unittest_gate import complete_result
    names = unittest.defaultTestLoader.getTestCaseNames(tests.NativeStoreArgv)
    require(set(names) == set(DIRECT_TESTS) and len(names) == 3, "original test inventory differs")
    output.mkdir(mode=0o700)
    calls = output / "processes"
    calls.mkdir(mode=0o700)
    original_subprocess = tests.subprocess
    records = []

    class ProcessRecorder:
        @staticmethod
        def run(*args, **kwargs):
            require(kwargs.get("timeout") == 3 and kwargs.get("capture_output") is True
                    and kwargs.get("check") is False and kwargs.get("env") == {"PATH": ""},
                    "original Store process budget or I/O relation changed")
            label = "call-" + str(len(records))
            data = kwargs.get("input", b"")
            save(calls / (label + ".input.bin"), data)
            record = {"args": [str(value) for value in args[0]],
                      "input": admission.pin(data), "timeout_seconds": 3,
                      "completed": False, "timed_out": False}
            records.append(record)
            started = time.monotonic_ns()
            primary, streams = None, None
            try:
                result = original_subprocess.run(*args, **kwargs)
                streams = (result.stdout, result.stderr)
                record.update(completed=True, returncode=result.returncode,
                              stdout=admission.pin(result.stdout), stderr=admission.pin(result.stderr))
                return result
            except subprocess.TimeoutExpired as exc:
                primary = exc
                streams = (exc.stdout or b"", exc.stderr or b"")
                record.update(timed_out=True, error=repr(exc))
                raise
            except BaseException as exc:
                primary = exc
                record["error"] = repr(exc)
                raise
            finally:
                record["elapsed_ns"] = time.monotonic_ns() - started
                failures = []
                if streams is not None:
                    for suffix, raw in zip(("stdout", "stderr"), streams):
                        record[suffix] = admission.pin(raw)
                        try:
                            save(calls / (label + "." + suffix + ".bin"), raw)
                        except BaseException as exc:
                            failures.append((suffix + "-retention", exc))
                record["retention_complete"] = not failures
                record["retention_errors"] = [
                    {"stage": stage, "error": repr(exc)} for stage, exc in failures]
                try:
                    save(calls / (label + ".json"), canonical(record))
                except BaseException as exc:
                    record["retention_complete"] = False
                    failures.append(("record-retention", exc))
                    record["retention_errors"].append(
                        {"stage": "record-retention", "error": repr(exc)})
                if failures:
                    detail = "; ".join(stage + ": " + repr(exc) for stage, exc in failures)
                    if primary is not None:
                        primary.add_note("Original Store process evidence: " + detail)
                    else:
                        raise admission.SourceRefused(detail) from failures[0][1]

    tests.subprocess = ProcessRecorder
    try:
        suite = runtime_suite(*selected, output / "original-suite")
        require(suite.countTestCases() == 3, "original direct Store suite incomplete")
        with (output / "tests.log").open("x", encoding="utf-8") as stream:
            result = unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)
        report = {"run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                  "skipped": len(result.skipped), "expected_failures": len(result.expectedFailures),
                  "unexpected_successes": len(result.unexpectedSuccesses),
                  "process_calls": len(records), "process_records": records}
        save(output / "REPORT.json", canonical(report))
        require(complete_result(result, 3), "all three original native Store controls must pass")
        return report
    finally:
        tests.subprocess = original_subprocess


def build(core_root, compiler, output):
    core_root, compiler, output = map(lambda path: Path(path).absolute(), (core_root, compiler, output))
    baseline, baseline_raw = admission.load_manifest()
    raw = admission.read_regular(HERE / "STORE_SOURCE_PINS.json")
    manifest = json.loads(raw, object_pairs_hook=admission.unique_object)
    admit_inputs(manifest, baseline)
    before = admission.capture_core(core_root, baseline)
    sources = {name: admission.capture(core_root, name, pin)
               for name, pin in manifest["current_files"].items()}
    plan = admit_plan(sources[PLAN])
    compiler_raw = admission.read_regular(compiler, max_bytes=B3_BYTES)
    require(admission.pin(compiler_raw) == {"bytes": B3_BYTES, "sha256": B3_SHA256},
            "retained B3 differs")
    driver = admission.read_regular(HERE / "build_store.py")
    from tools import hia_native_store_contract as contract
    from tools import build_hia_agent_store as original
    from tools.qualify_hia_native_store import artifacts
    require(original.ROOT == core_root and contract.ROOT == core_root,
            "Store helpers were not loaded from the selected complete Core")
    contract.validate_original_sources(core_root)
    output.mkdir(mode=0o700)
    stages = NativeStages(compiler, compiler_raw, digest(sources["tools/hia_selfhost_child.py"]))
    report = {"schema": "hepta.hia.retained-read-native-store-development-build.v1",
        "profile": PROFILE, "core": manifest["core"], "retained_B3": admission.pin(compiler_raw),
        "source_manifest": admission.pin(raw), "build_driver": admission.pin(driver),
        "fresh_cold_campaign": None, "historical_compiler_binary_input": False,
        "required_test_names": list(DIRECT_TESTS), "required_companions": list(COMPANIONS),
        "phase": "compatibility-source", "passed": False,
        **{key: False for key in FALSE_BOUNDARIES}}
    started = time.monotonic()
    try:
        v95, lineage = compatibility(output / "v95-source", compiler,
            sources["examples/hia_bootstrap/agent_store_compiler_v95.hepta"], stages)
        report["compatibility_lineage"] = lineage
        report["phase"] = "native-store"
        executable, engine_record = engine(output / "engine", v95, sources, plan, stages)
        report["engine"] = engine_record
        report["phase"] = "native-companions"
        initializer = companion(output / "initialize", compiler, sources, stages, "initialize")
        batch = companion(output / "batch", compiler, sources, stages, "batch")
        cost, link = cost_sequence(output / "cost-sequence", compiler, sources, stages)
        report["cost_link"] = link
        selected = (executable, output / "engine/module-root", initializer, batch, cost)
        before_artifacts = artifacts(*selected)
        report["artifacts"] = before_artifacts
        report["phase"] = "original-direct-runtime"
        controls = run_direct_tests(selected, output / "controls")
        require(artifacts(*selected) == before_artifacts, "native Store artifacts changed")
        require(len(stages.calls) == 49, "complete original Store component stage inventory differs")
        report.update(passed=True, phase="completed", original_direct_controls=controls,
                      development_original_direct_controls_passed=True)
    except BaseException:
        report.update(passed=False, error=traceback.format_exc())
        raise
    finally:
        try:
            stages.recheck()
            require(admission.capture_core(core_root, baseline) == before, "complete Core changed")
            for name, expected in manifest["current_files"].items():
                require(admission.capture(core_root, name, expected) == sources[name],
                        "captured Store source changed")
            require(admission.read_regular(HERE / "STORE_SOURCE_PINS.json") == raw
                    and admission.read_regular(HERE / "build_store.py") == driver
                    and admission.read_regular(admission.ROOT / "SOURCE_PINS.json") == baseline_raw,
                    "Store source author or original inventory changed")
            contract.validate_original_sources(core_root)
            report["source_after"] = True
        except BaseException:
            report.update(passed=False, source_after=False, source_after_error=traceback.format_exc())
            raise
        finally:
            report.update(native_compile_or_pack_calls=len(stages.calls), native_calls=stages.calls,
                          native_stage_attempts=stages.attempts,
                          complete_core_source_files=len(before),
                          complete_core_snapshot=admission.pin(canonical(before)),
                          elapsed_seconds=time.monotonic() - started)
            try:
                stages.close()
            except BaseException:
                report.update(passed=False, mappings_closed=False, mapping_cleanup_error=traceback.format_exc())
                save(output / "BUILD.json", canonical(report))
                raise
            else:
                report["mappings_closed"] = True
                save(output / "BUILD.json", canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build(args.core_source_root, args.compiler, args.output)
    print(json.dumps({"passed": report["passed"],
                      "native_compile_or_pack_calls": report["native_compile_or_pack_calls"],
                      "whole_worker_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
