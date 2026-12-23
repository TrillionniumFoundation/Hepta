"""Native compiler and typed-target controls for the explicit word64 profile.

Only B0 uses the host machine emitter. HIA builds B1/B2 and the complete object
owners. The independent typed-target test uses GNU as/ld only to resolve the
produced ELF object's relocations and a fixed two-pointer test adapter. This is
component correctness evidence, not complete current-G3 or service qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIMIT = 1 << 20
LEGACY_SHA = "8a1fa7574fc6da1ea7dd8184dc93615d2854277ea7eae04df3b4e94ef88e7083"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def create(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def capture(path):
    a = path.lstat()
    require(stat.S_ISREG(a.st_mode) and a.st_nlink == 1, "one ordinary file required")
    raw, z = path.read_bytes(), path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    identity = tuple(getattr(a, k) for k in fields)
    require(identity == tuple(getattr(z, k) for k in fields) and len(raw) == a.st_size, "file changed")
    return raw, identity


def legacy_source(generator, v5, prior):
    text = generator.extend(generator.original_source(v5, prior), v5, prior)
    for name, old, new in (
        ("module_frame", "if (effects & 14) != effects:", "if effects != 14:"),
        ("module_function",
         "if (effects & 14) != effects or borrowed_signature(w, fb, count, rt) != 1:",
         "if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:"),
        ("module_value_operation",
         "if (at < 1 or at > 4) and (at != 5 or (op != 345 and op != 346)):",
         "if at != 1 and (at != 5 or (op != 345 and op != 346)):"),
    ):
        text = prior.set_definition(text, name, prior.replace_once(prior.definition(text, name), old, new))
    original = generator.original_source(v5, prior)
    for name in ("signature_resources", "resource_block", "resource_edge"):
        text = prior.set_definition(text, name, prior.definition(original, name))
    raw, _core, _names = prior.build(text, v5)
    require(sha256(raw).hexdigest() == LEGACY_SHA, "complete original word64 source differs")
    return raw


def run(root, output):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode interpreter required")
    require(root == ROOT and root.resolve(strict=True) == root, "exact source root required")
    require(not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ), "ambient selector refused")
    require(output.resolve() == output and not output.exists() and not output.is_relative_to(root),
            "fresh external absolute output required")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_selfhost import build_seed
    from tools.hia_selfhost_process_owner import run_owned
    from experiments.hia_compiler_modules_v5_workspace.compile_workspace import owner_completed
    from . import generate_word64_object as generator, word64_admission, word64_effect_cases, word64_unsigned_cases
    tracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode().split("\0")
    paths = {root / p for p in tracked if p}
    paths.update(HERE / p for p in word64_admission.SOURCE_FILES)
    captures = {p: capture(p) for p in sorted(paths)}
    index = {str(p.relative_to(root)): {**pin(raw), "physical": list(identity)}
             for p, (raw, identity) in captures.items()}
    create(output / "source-before.json", canonical(index))
    result = {"schema": "hepta.audit.word64-native-effects.v1", "status": "HOLD", "native_calls": [],
              "source_root": str(root), "source_files": len(captures), "target_groups": [],
              "complete_current_G3_qualified": False, "whole_controller_qualified": False,
              "production_activated": False, "all_input_refinement_proved": False,
              "budgets": {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3,
                          "address_bytes": 256 << 20, "output_bytes": LIMIT, "workspace_bytes": LIMIT},
              "test_target_linker": "GNU as/ld mechanical relocation; not a qualified HIA linker"}
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="hia-word64-effect-author-") as temp:
            keys = ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")
            for key in keys:
                os.environ[key] = temp
            try:
                sys.path.insert(0, str(root / "experiments/hia_compiler_modules_v5"))
                import generate_compiler_module_v5 as v5
                from experiments.hia_compiler_owners_modular import generate_recursive_object as prior
                raw, _core, metadata = generator.document()
                old_raw = legacy_source(generator, v5, prior)
            finally:
                for key in keys:
                    os.environ.pop(key)
        require(raw == (HERE / generator.SOURCE_NAME).read_bytes()
                and canonical(metadata) == (HERE / generator.METADATA_NAME).read_bytes(),
                "current complete generated owner differs")
        cases = word64_effect_cases.cases()
        targets = word64_unsigned_cases.documents()
        create(output / "cases.json", canonical([
            {**{k: row[k] for k in ("name", "accepted", "legacy")}, **pin(row["packet"])} for row in cases]))
        create(output / "target-inputs.json", canonical([
            {**{k: row[k] for k in ("name", "kind", "origin", "samples")}, "packet": pin(row["packet"])}
            for row in targets]))
        compiled = output / "compiled"
        compiled.mkdir(mode=0o700)
        seed, result["seed_receipt"] = build_seed(compiled)
        child = root / "tools/hia_selfhost_child.py"
        child_raw = child.read_bytes()

        def owned(command, folder):
            owner = run_owned(command, cwd=folder, env=dict(os.environ),
                stdout_path=folder / "stdout.raw", stderr_path=folder / "stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            require(owner_completed(owner), "original 20+3 owner did not complete: " + folder.name)
            # The caller observes the supervisor exit; the raw receipt alone does not.
            # Preserve that actual return separately instead of inventing it on replay.
            create(folder / "owner-observed.json", canonical(owner))
            return owner

        def invoke(label, image, source, image_format="flat-x86-64"):
            require(type(source) is bytes and 0 < len(source) <= LIMIT, "bounded immutable packet required")
            folder = output / label
            folder.mkdir(mode=0o700)
            before = capture(image)
            input_path, output_path = folder / "input.bin", folder / "output.bin"
            create(input_path, source)
            request = {"format": image_format, "image": str(image), "image_sha256": pin(before[0])["sha256"],
                       "source": str(input_path), "source_sha256": pin(source)["sha256"],
                       "capacity": LIMIT, "workspace_size": LIMIT, "workspace_fill": 0, "output": str(output_path)}
            create(folder / "request.json", canonical(request))
            owned([sys.executable, "-I", "-S", "-B", str(child), str(folder / "request.json")], folder)
            receipt = json.loads((folder / "stdout.raw").read_bytes())
            data = output_path.read_bytes()
            require(receipt.get("status") == "returned" and type(receipt.get("abi_status")) is int
                    and receipt["abi_status"] == 0 and type(receipt.get("core_u32")) is int
                    and 0 <= receipt["core_u32"] <= 0xffffffff
                    and receipt.get("source_unchanged") is True
                    and receipt.get("source_sha256") == pin(source)["sha256"]
                    and receipt.get("image_sha256") == pin(before[0])["sha256"]
                    and receipt.get("output_sha256") == pin(data)["sha256"]
                    and receipt.get("forbidden_compiler_modules_loaded") == []
                    and receipt.get("limits") == {"cpu_seconds": 10, "address_bytes": 256 << 20,
                        "core_dumpable": False, "stack_bytes": 8 << 20,
                        "output_capacity": LIMIT, "workspace_bytes": LIMIT}
                    and len(data) == LIMIT and capture(image) == before
                    and child.read_bytes() == child_raw and input_path.read_bytes() == source,
                    "actual compiler or retained bytes differ: " + label)
            result["native_calls"].append({"label": label, "input": pin(source), "image": pin(before[0]),
                "output": pin(data), "core_u32": receipt["core_u32"],
                "workspace_error": receipt["workspace_header"]["40"],
                "owner": pin((folder / "owner.json").read_bytes()),
                "receipt": pin((folder / "stdout.raw").read_bytes())})
            return receipt["core_u32"], data

        def compile_image(label, compiler, source, image_format="flat-x86-64"):
            size, data = invoke(label, compiler, source, image_format)
            require(0 < size <= LIMIT and data[size:] == b"\xa5" * (LIMIT - size),
                    "complete compiler image was not produced")
            path = compiled / (label + ".image.bin")
            create(path, data[:size])
            return path

        compiler_source = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        first = compile_image("B1", seed, compiler_source, "seed-shared")
        second = compile_image("B2", first, compiler_source)
        require(first.read_bytes() == second.read_bytes(), "B1/B2 fixed point differs")
        old = compile_image("legacy-object", second, old_raw)
        current = compile_image("current-object", second, raw)
        checks = []
        for row in cases:
            size, data = invoke("case-" + row["name"], current, row["packet"])
            if row["accepted"]:
                require(64 < size <= LIMIT and data[:7] == b"\x7fELF\x02\x01\x01"
                        and struct.unpack_from("<HHI", data, 16) == (1, 62, 1)
                        and data[size:] == b"\xa5" * (LIMIT - size),
                        "valid case refused: " + row["name"])
            else:
                require(size == 0xffffffff and data == b"\xa5" * LIMIT,
                        "invalid case admitted or wrote output: " + row["name"])
            if row["legacy"]:
                require(invoke("legacy-" + row["name"], old, row["packet"]) == (size, data),
                        "original full object bytes changed: " + row["name"])
            checks.append({"name": row["name"], "accepted": row["accepted"],
                           "legacy_object_bytes_equal": row["legacy"], "passed": True})
        result["checks"] = checks

        tool_paths = {name: Path(shutil.which(name) or "").resolve(strict=True) for name in ("as", "ld")}
        tools = {name: capture(path) for name, path in tool_paths.items()}
        result["mechanical_tools"] = {name: {"path": str(tool_paths[name]), **pin(value[0])}
                                      for name, value in tools.items()}
        adapter = output / "adapter"
        adapter.mkdir(mode=0o700)
        symbol = (v5.PUBLIC_PREFIX + b"03.f0").decode("ascii")
        adapter_source = (".text\n.global hia_word64_type_probe\n.type hia_word64_type_probe,@function\n"
            "hia_word64_type_probe:\n jmp " + symbol + "\n"
            ".size hia_word64_type_probe,.-hia_word64_type_probe\n"
            ".section .note.GNU-stack,\"\",@progbits\n").encode()
        create(adapter / "adapter.S", adapter_source)
        owned([str(tool_paths["as"]), "--64", "-o", str(adapter / "adapter.o"), str(adapter / "adapter.S")], adapter)
        target_child = HERE / "word64_type_child.py"
        target_child_raw = target_child.read_bytes()
        for row in targets:
            size, data = invoke("target-compile-" + row["name"], current, row["packet"])
            require(64 < size <= LIMIT and data[:7] == b"\x7fELF\x02\x01\x01"
                    and data[size:] == b"\xa5" * (LIMIT - size), "complete typed target not produced")
            folder = output / ("target-" + row["name"])
            folder.mkdir(mode=0o700)
            create(folder / "source.json", canonical(row["core"]))
            create(folder / "target.o", data[:size])
            linked = folder / "target.so"
            owned([str(tool_paths["ld"]), "-shared", "-Bsymbolic", "--no-undefined", "--build-id=none",
                   "-o", str(linked), str(adapter / "adapter.o"), str(folder / "target.o")], folder)
            linked_capture = capture(linked)
            execute = folder / "execute"
            execute.mkdir(mode=0o700)
            request = {"image": str(linked), "image_sha256": pin(linked_capture[0])["sha256"],
                       "samples": row["samples"]}
            request_raw = canonical(request)
            create(execute / "request.json", request_raw)
            owned([sys.executable, "-I", "-S", "-B", str(target_child),
                   str(execute / "request.json"), sha256(request_raw).hexdigest()], execute)
            observed = json.loads((execute / "stdout.raw").read_bytes())
            expected = [{**sample, "C_status": 0, "actual": sample["expected"],
                         "backings_unchanged": True, "complete_RX_bytes_unchanged": True}
                        for sample in row["samples"]]
            require(observed == {"status": "TYPED_TARGET_NATIVE_RETURNED",
                        "image_sha256": pin(linked_capture[0])["sha256"],
                        "request_sha256": sha256(request_raw).hexdigest(),
                        "observations": expected, "all_seals": True, "target_entries": len(expected)}
                    and capture(linked) == linked_capture and target_child.read_bytes() == target_child_raw,
                    "typed target result or full image custody differs: " + row["name"])
            result["target_groups"].append({"name": row["name"], "kind": row["kind"], "origin": row["origin"],
                "entries": len(expected), "source": pin(canonical(row["core"])),
                "object": pin(data[:size]), "linked_test_image": pin(linked_capture[0]),
                "owner": pin((execute / "owner.json").read_bytes()),
                "observation": pin((execute / "stdout.raw").read_bytes()), "passed": True})
        require(len(checks) == 142 and len(result["target_groups"]) == 27
                and all(c["passed"] is True for c in checks)
                and all(capture(tool_paths[name]) == value for name, value in tools.items()),
                "incomplete native inventory or changed mechanical tool")
        result["target_entries"] = sum(row["entries"] for row in result["target_groups"])
        result["status"] = "WORD64_NATIVE_EFFECT_AND_TYPE_CONTROLS_PASSED"
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        result["seconds"] = time.monotonic() - started
        result["source_unchanged"] = all(capture(p) == value for p, value in captures.items())
        if result["source_unchanged"] is not True:
            result["status"] = "HOLD"
        create(output / "report.json", canonical(result))
        require(result["source_unchanged"], "source changed during native controls")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if __package__ in (None, ""):
        sys.path.insert(0, str(ROOT))
        import importlib
        module = importlib.import_module("experiments.hia_word64_consumers.qualify_word64_effects")
        result = module.run(args.compiler_root, args.output)
    else:
        result = run(args.compiler_root, args.output)
    print(json.dumps({"status": result["status"], "cases": len(result["checks"]),
                      "native_compiler_calls": len(result["native_calls"]),
                      "target_entries": result["target_entries"], "seconds": result["seconds"]}, sort_keys=True))


if __name__ == "__main__":
    main()
