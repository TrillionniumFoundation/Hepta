"""Rebuild isolated installation members through actual current Core7f HIA.

The original three-member/21-refusal qualifier is unchanged. Its two packet
helpers are isolated from unrelated historical Python builders. This component
does not publish a Worker subject, replace a matching-source cold receipt, or
activate an installed Worker.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from hashlib import sha1
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import types

HERE = Path(__file__).resolve().parent
CORE_ROOT = HERE.parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from experiments.hia_native_worker_release_recovery_v1 import collection_contract
from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_release_recovery_v1 import qualify_collection

PROGRAMS = (
    "source_build_policy", "source_build_packer", "source_release_kit",
    "source_filter_member", "worker_install_owner", "worker_install_dag",
    "worker_install_owner_packer", "worker_config_bind", "worker_config_json",
    "worker_config_bind_packer", "controller_install", "controller_probe",
    "controller_install_packer", "sha256_stream",
)
BUNDLE_MAGIC = int.from_bytes(b"HIAREL01", "little")
ROLE_NAMES = ("source_build_policy.hepta", "selfhost.hepta", "source_build_packer.hepta")
AUTHOR_FILES = ("__init__.py", "qualify_owner.py")


def source_pin(raw):
    return {"bytes": len(raw), "mode": "100644",
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def capture_author():
    return {name: admission.pin(admission.capture(
        HERE, name, source_pin(admission.read_regular(HERE / name)))) for name in AUTHOR_FILES}


def load_inputs():
    raw = admission.read_regular(HERE / "SOURCE_PINS.json")
    manifest = json.loads(raw, object_pairs_hook=admission.unique_object)
    if (manifest["core"] != {"commit": admission.CORE_COMMIT, "tree": admission.CORE_TREE}
            or manifest["historical"] != {"commit": admission.HISTORICAL_COMMIT,
                                           "tree": admission.HISTORICAL_TREE}
            or manifest["whole_worker_release_qualified"] is not False
            or manifest["subject_publication_authorized"] is not False
            or manifest["dependency_source"] != {
                "commit": "83450d4493d97ed06c53da65948ae2e55cb84e32",
                "tree": "c6033fc943bb8cb445ca0d4a9a8b0c9b5c4406fb"}):
        raise admission.SourceRefused("installation component source boundary differs")
    dependencies = {name: admission.pin(admission.capture(admission.ROOT, name, expected))
                    for name, expected in manifest["dependency_files"].items()}
    captured = {name: admission.capture(HERE / "historical", name, expected)
                for name, expected in manifest["component_files"].items()}
    return manifest, raw, captured, dependencies


def exact_functions(source, names, namespace):
    """Load listed, pinned mechanical helpers without unrelated build imports."""
    selected = [node for node in ast.parse(source).body
                if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in selected} != set(names) or len(selected) != len(names):
        raise admission.SourceRefused("original mechanical helper inventory differs")
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<original-helpers>", "exec"), namespace)
    return namespace


def packet_helpers(captured):
    namespace = {"struct": struct, "ROLE_NAMES": ROLE_NAMES, "BUNDLE_MAGIC": BUNDLE_MAGIC}
    exact_functions(captured["tools/build_hia_source_build.py"],
                    ("_named_source_request", "_source_bundle", "_compiled_sources"), namespace)
    exact_functions(captured["tools/build_hia_native_store_release.py"],
                    ("_member_with_objects",), namespace)
    return namespace


def source_template(captured, root):
    constants = []
    for node in ast.parse(captured["tools/generate_hia_source_build.py"]).body:
        if isinstance(node, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == "POLICY" for t in node.targets):
                break
            constants.append(node)
    namespace = {"__file__": str(root / "tools/generate_hia_source_build.py"),
                 "Path": Path, "struct": struct, "subprocess": subprocess, "tempfile": tempfile}
    exec(compile(ast.Module(body=constants, type_ignores=[]), "<original-source-layout>", "exec"), namespace)
    exact_functions(captured["tools/generate_hia_source_build.py"], ("template",), namespace)
    return namespace["template"]()


def packed_elf(packer, magic, parts, prefix, holes, indices):
    wire = magic + struct.pack("<" + "Q" * len(parts), *map(len, parts)) + b"".join(parts)
    actual = collection_contract.Native(packer).invoke(wire)
    expected = bytearray(prefix + b"".join(parts))
    struct.pack_into("<2Q", expected, 96, len(expected), len(expected))
    for name, index in indices.items():
        site = holes[name]
        target = len(prefix) + sum(map(len, parts[:index]))
        struct.pack_into("<i", expected, site, target - site - 4)
    if actual != expected:
        raise admission.SourceRefused("complete native ELF differs from original adapter and images")
    return actual


@contextmanager
def packet_imports(helpers):
    previous = {}
    for name, functions in (
        ("tools.build_hia_source_build", ("_named_source_request",)),
        ("tools.build_hia_native_store_release", ("_member_with_objects",)),
    ):
        previous[name] = sys.modules.get(name)
        module = types.ModuleType(name)
        for function in functions:
            setattr(module, function, helpers[function])
        sys.modules[name] = module
    try:
        yield
    finally:
        for name, module in previous.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def qualify(output, compiler):
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    report = {
        "schema": "hepta.hia.native-worker-install-owner-recovery.v1",
        "component_profile": "isolated-historical-install-members-on-core7f-development-v1",
        "passed": False, "whole_worker_release_qualified": False,
        "subject_publication_authorized": False, "cold_qualified": False,
        "ordinary_mcp_worker_qualified": False, "installed_worker_qualified": False,
        "release_or_recovery_qualified": False, "production_activated": False,
        "original_member_qualifier_changed": False,
        "original_member_call_timeout_seconds": 180,
        "current_native_compile_limit_seconds": 20,
        "calls": [], "compilations": {}, "products": {},
    }
    try:
        author_before = capture_author()
        report["author_sources_before"] = author_before
        manifest, manifest_raw, captured, dependencies = load_inputs()
        base_manifest, base_raw = admission.load_manifest()
        base_captured = admission.capture_component(admission.ROOT / "historical", base_manifest)
        merged = dict(base_captured)
        for name, raw in captured.items():
            if name in merged and merged[name] != raw:
                raise admission.SourceRefused("isolated historical inputs disagree: " + name)
            merged[name] = raw
        report.update(core=manifest["core"], historical=manifest["historical"],
                      source_manifest=admission.pin(manifest_raw),
                      collection_source_manifest=admission.pin(base_raw),
                      dependency_sources=dependencies,
                      component_sources={n: admission.pin(b) for n, b in merged.items()})
        before = admission.capture_core(CORE_ROOT, base_manifest)
        report["core_sources_before"] = before
        compiler = Path(compiler).resolve(strict=True)
        compiler_raw = admission.read_regular(compiler, max_bytes=qualify_collection.B3_BYTES)
        if (admission.pin(compiler_raw) != {"bytes": qualify_collection.B3_BYTES,
                                           "sha256": qualify_collection.B3_SHA256}
                or before[qualify_collection.B3_SOURCE] != {
                    "bytes": qualify_collection.B3_SOURCE_BYTES,
                    "sha256": qualify_collection.B3_SOURCE_SHA256}):
            raise admission.SourceRefused("compiler and source are outside current Core7f")
        report["compiler"] = admission.pin(compiler_raw)
        source_view = output / "source-view"
        source_view.mkdir(mode=0o700)
        for name, raw in merged.items():
            target = source_view / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o644)
        compiler_source = admission.capture(CORE_ROOT, qualify_collection.B3_SOURCE,
                                            base_manifest["core_files"][qualify_collection.B3_SOURCE])
        (source_view / qualify_collection.B3_SOURCE).write_bytes(compiler_source)
        (source_view / qualify_collection.B3_SOURCE).chmod(0o644)
        report["full_worker_source_admission"] = admission.full_worker_source_status(
            CORE_ROOT, source_view, base_manifest)
        helpers = packet_helpers(captured)
        from tools.qualify_hia_selfhost import compile_stage
        images = {}
        (output / "compiled").mkdir(mode=0o700)
        for name in PROGRAMS:
            logical = "examples/hia_bootstrap/" + name + ".hepta"
            image, receipt = compile_stage(output / "compiled", name, compiler,
                                            merged[logical], output_extension=".flat")
            images[name] = image.read_bytes()
            report["compilations"][logical] = {
                "source": admission.pin(merged[logical]), "image": admission.pin(images[name]),
                "native_compile_receipt": receipt,
            }
        call_directory = output / "calls"
        call_directory.mkdir(mode=0o700)

        def recorded_run(argv, **options):
            index = len(report["calls"])
            prefix = call_directory / str(index)
            wire = options.get("input", b"")
            prefix.with_suffix(".input.bin").write_bytes(wire)
            start = time.monotonic()
            try:
                result = subprocess.run(argv, **options)
            except subprocess.TimeoutExpired as exc:
                stdout, stderr = exc.stdout or b"", exc.stderr or b""
                prefix.with_suffix(".stdout.bin").write_bytes(stdout)
                prefix.with_suffix(".stderr.bin").write_bytes(stderr)
                report["calls"].append({
                    "index": index, "argv": list(map(str, argv)), "timed_out": True,
                    "elapsed_seconds": time.monotonic() - start,
                    "input": admission.pin(wire), "stdout": admission.pin(stdout),
                    "stderr": admission.pin(stderr), "timeout_seconds": options.get("timeout")})
                raise
            prefix.with_suffix(".stdout.bin").write_bytes(result.stdout)
            prefix.with_suffix(".stderr.bin").write_bytes(result.stderr)
            report["calls"].append({
                "index": index, "argv": list(map(str, argv)), "returncode": result.returncode,
                "elapsed_seconds": time.monotonic() - start,
                "program": admission.pin(Path(argv[0]).read_bytes()),
                "input": admission.pin(wire), "stdout": admission.pin(result.stdout),
                "stderr": admission.pin(result.stderr), "timeout_seconds": options.get("timeout"),
            })
            return result

        def call(program, operation, wire):
            result = recorded_run([str(program), operation], input=wire, capture_output=True,
                                  env={"PATH": ""}, timeout=120)
            if result.returncode or result.stderr:
                raise admission.SourceRefused("native component command refused: " + operation)
            return result.stdout

        prefix, holes = source_template(captured, source_view)
        indices = {"policy_initial_hole": 0, "policy_hole": 0, "compiler_hole": 1, "packer_hole": 2}
        for name, policy in (("hia-source-build", "source_build_policy"),
                             ("hia-source-kit", "source_release_kit")):
            raw = packed_elf(images["source_build_packer"], b"HIASBL01",
                             [images[policy], compiler_raw, images["source_build_packer"]],
                             prefix, holes, indices)
            target = output / name
            target.write_bytes(raw)
            target.chmod(0o500)
            report["products"][name] = {**admission.pin(raw), "complete_elf_comparison": True}
        seed, kit = output / "hia-source-build", output / "hia-source-kit"
        if call(seed, "compile", compiler_source) != compiler_raw:
            raise admission.SourceRefused("native source compiler did not reproduce current B3")
        selected_sources = dict(zip(ROLE_NAMES, (
            merged["examples/hia_bootstrap/source_build_policy.hepta"], compiler_source,
            merged["examples/hia_bootstrap/source_build_packer.hepta"]), strict=True))
        selected_images = dict(zip(ROLE_NAMES, (images["source_build_policy"], compiler_raw,
                                               images["source_build_packer"]), strict=True))
        wire = helpers["_source_bundle"](selected_sources.values())
        previous_kit = None
        for generation in (1, 2):
            built = call(seed, "build", wire)
            if helpers["_compiled_sources"](built, selected_sources) != selected_images:
                raise admission.SourceRefused("native source seed images differ")
            if previous_kit is not None and built != previous_kit:
                raise admission.SourceRefused("native source seed generations differ")
            if call(seed, "pack", built) != seed.read_bytes():
                raise admission.SourceRefused("native source seed did not reproduce its complete ELF")
            (output / ("sourcekit-generation-" + str(generation) + ".hiadat")).write_bytes(built)
            previous_kit = built
        report["native_seed_generations_equal"] = 2
        original = types.ModuleType("original_worker_member_qualification")
        original.__file__ = str(source_view / "tools/qualify_hia_worker_install_sources.py")
        exec(compile(captured["tools/qualify_hia_worker_install_sources.py"], original.__file__, "exec"),
             original.__dict__)
        original.subprocess = types.SimpleNamespace(run=recorded_run)
        previous_path = list(sys.path)
        try:
            with packet_imports(helpers):
                members = original.qualify(source_view, seed, kit, output / "original-member-controls")
        finally:
            sys.path[:] = previous_path
        if (members["status"] != "passed" or len(members["members"]) != 3
                or members["refusal_cases"] != 21 or len(members["calls"]) != 39):
            raise admission.SourceRefused("original complete member control inventory differs")
        report["original_member_qualification"] = members
        namespace = {"ROOT": source_view, "Path": Path, "tempfile": tempfile,
                     "subprocess": subprocess, "struct": struct}
        exact_functions(captured["tools/generate_hia_worker_install_owner.py"],
                        ("worker_template",), namespace)
        prefix, holes = namespace["worker_template"]()
        owner = packed_elf(images["worker_install_owner_packer"], b"HIAWIPK1",
                           [images["worker_install_owner"], images["worker_install_dag"],
                            images["sha256_stream"]], prefix, holes,
                           {"policy_hole": 0, "stage_hole": 1, "sha_hole": 2})
        produced = output / "original-member-controls/hia-worker-install-owner/hia-worker-install-owner"
        if produced.read_bytes() != owner:
            raise admission.SourceRefused("named native owner differs from complete independent ELF")
        report["products"]["hia-worker-install-owner"] = {
            **admission.pin(owner), "complete_elf_comparison": True, "named_source_builder_equal": True}
        after = admission.capture_core(CORE_ROOT, base_manifest)
        report["core_sources_after"] = after
        report["author_sources_after"] = capture_author()
        if (after != before or load_inputs()[1:] != (manifest_raw, captured, dependencies)
                or admission.load_manifest()[1] != base_raw
                or admission.capture_component(admission.ROOT / "historical", base_manifest) != base_captured
                or report["author_sources_after"] != author_before
                or admission.read_regular(compiler, max_bytes=qualify_collection.B3_BYTES) != compiler_raw
                or any(admission.capture(source_view, n, source_pin(b)) != b for n, b in merged.items())
                or (source_view / qualify_collection.B3_SOURCE).read_bytes() != compiler_source):
            raise admission.SourceRefused("installation component source changed")
        report["passed"] = True
        return report
    except BaseException as exc:
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
        (output / "qualification.json").write_bytes(raw)
        print(json.dumps({"passed": report["passed"], "report": str(output / "qualification.json"),
                          "sha256": admission.pin(raw)["sha256"], "native_calls": len(report["calls"]),
                          "whole_worker_release_qualified": False}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.output, args.compiler)


if __name__ == "__main__":
    main()
