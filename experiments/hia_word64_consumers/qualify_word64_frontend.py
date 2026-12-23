#!/usr/bin/env python3
"""Real complete HIA frontend import-effect regression; original G3 is separate.

B0 uses the existing host seed. HIA B1/B2 compile both complete frontend owners.
Each native owner keeps 20 s wall, 10 s CPU, 256 MiB address and 3 s cleanup.
The original bool owner remains mask-14-only. No generated target is executed.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIMIT = 1 << 20
SCHEMA = "hepta.audit.word64-import-effects-native.v1"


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
    from experiments.hia_word64_consumers.qualify_word64_effects import capture as actual
    return actual(path)


def child(request_path, expected_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(4, 0, 0, 0, 0) == 0, "dumpability control unavailable")
    sys.path.insert(0, str(ROOT))
    from hepta.hia_json_preflight_native import NativeHiaJsonImage, MAX_NODES, MAX_DEPTH
    from hepta.hia_json_decode_native import arena_sizes
    from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler
    request_raw, request_identity = capture(request_path)
    require(sha256(request_raw).hexdigest() == expected_sha, "explicit original request digest differs")
    q = json.loads(request_raw)
    require(set(q) == {"schema", "source_root", "profile", "image", "image_sha256", "cases",
        "cases_sha256", "implementation_sha256", "budgets"} and q["schema"] == SCHEMA
        and q["source_root"] == str(ROOT) and q["profile"] in ("legacy-bool", "import-effects")
        and q["budgets"] == {"wall_seconds": 20, "CPU_seconds": 10, "address_bytes": 256 << 20,
                            "cleanup_seconds": 3, "output_bytes": LIMIT},
        "closed native frontend request and original limits required")
    implementation = capture(Path(__file__).resolve())
    require(sha256(implementation[0]).hexdigest() == q["implementation_sha256"], "native observer changed")
    image_path, case_path = Path(q["image"]), Path(q["cases"])
    image_before, cases_before = capture(image_path), capture(case_path)
    require(sha256(image_before[0]).hexdigest() == q["image_sha256"]
        and 0 < len(image_before[0]) <= LIMIT
        and sha256(cases_before[0]).hexdigest() == q["cases_sha256"], "fixed compiled image/cases differ")
    rows = json.loads(cases_before[0])
    require(type(rows) is list and len(rows) == 23
        and len({row["name"] for row in rows}) == 23, "whole fixed frontend matrix required")
    folder = request_path.parent
    require(folder == Path.cwd() and request_path.name == "request.json", "private native matrix owner required")
    observations = []
    class QualificationFrontend(OwnedFlatCompiler):
        # This fixture accepts only the image bound by the parent's complete
        # B2 compilation receipt. It is not a selectable production owner.
        def __init__(self):
            self.folder, self.role, self.image, self.observations = folder, "frontend", image_before[0], observations
            self.loaded = NativeHiaJsonImage(self.image, q["image_sha256"])
            self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
            require(self.address and ctypes.string_at(self.address, len(self.image)) == self.image,
                    "complete RX frontend differs")
    owner = QualificationFrontend()
    results = []
    try:
        for row in rows:
            require(set(row) == {"name", "wire_hex", "wire_sha256", "accepted", "legacy"},
                    "closed fixed frontend case required")
            raw = bytes.fromhex(row["wire_hex"])
            require(0 < len(raw) <= LIMIT and sha256(raw).hexdigest() == row["wire_sha256"],
                    "complete actual module input differs")
            workspace_size, key_bytes = arena_sizes(len(raw), MAX_NODES, MAX_DEPTH)
            output_size = max(LIMIT, key_bytes)
            require(output_size == LIMIT and workspace_size <= LIMIT,
                    "small frontend regression exceeds its original allocation profile")
            initial = bytearray(workspace_size)
            struct.pack_into("<3Q", initial, 40, 1, MAX_NODES, MAX_DEPTH)
            status, output, _workspace = owner.invoke(raw, bytes(output_size), bytes(initial),
                output_limit=output_size, workspace_limit=workspace_size)
            results.append({"name": row["name"], "status": status, "output_sha256": sha256(output).hexdigest()})
        require(capture(image_path) == image_before and capture(case_path) == cases_before
            and capture(request_path) == (request_raw, request_identity)
            and capture(Path(__file__).resolve()) == implementation, "frontend inputs changed during calls")
        report = {"schema": SCHEMA, "status": "FRONTEND_MATRIX_RETURNED", "profile": q["profile"],
            "request_sha256": expected_sha, "image_sha256": q["image_sha256"], "cases_sha256": q["cases_sha256"],
            "completed_native_calls": len(observations), "observations": observations, "results": results,
            "retained_inputs_unchanged": True, "compiled_subject_executed": False}
        create(folder / "native-result.json", canonical(report))
    finally:
        owner.loaded._entry = None
        owner.loaded._mapping.close()


def run(root, output):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated nonwriting interpreter required")
    require(root == ROOT and root.resolve(strict=True) == root, "exact complete source root required")
    require(not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ), "ambient native selector refused")
    require(output.is_absolute() and output.resolve() == output and not output.exists()
        and not output.is_relative_to(root), "fresh external output required")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_selfhost import build_seed
    from tools.hia_selfhost_process_owner import run_owned
    from experiments.hia_compiler_modules_v5_workspace.compile_workspace import owner_completed
    from experiments.hia_word64_consumers import word64_admission as w
    from experiments.hia_word64_consumers import generate_word64_frontend as generator
    from experiments.hia_word64_consumers import word64_frontend_cases as cases
    from experiments.hia_word64_consumers.word64_pipeline import expected_packet
    tracked = subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), "ls-files", "-z"]).decode().split("\0")
    paths = {root / name for name in tracked if name}
    paths.update(HERE / name for name in w.SOURCE_FILES)
    captures = {path: capture(path) for path in sorted(paths)}
    index = {str(path.relative_to(root)): {**pin(raw), "physical": list(identity)}
        for path, (raw, identity) in captures.items()}
    create(output / "source-before.json", canonical(index))
    result = {"schema": SCHEMA, "status": "HOLD", "source_root": str(root),
        "source_files": len(captures), "native_compile_calls": [], "matrices": [],
        "complete_current_G3_qualified": False, "full_cold_qualified": False,
        "whole_controller_qualified": False, "production_activated": False,
        "all_input_refinement_proved": False, "budgets_per_owner": {
            "wall_seconds": 20, "CPU_seconds": 10, "address_bytes": 256 << 20,
            "cleanup_seconds": 3, "output_bytes": LIMIT}}
    started = time.monotonic_ns()
    try:
        with tempfile.TemporaryDirectory(prefix="hia-word64-frontend-generator-") as temp:
            keys = ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")
            for key in keys:
                os.environ[key] = temp
            try:
                raw, _core, metadata = generator.document()
            finally:
                for key in keys:
                    os.environ.pop(key)
        require(raw == (HERE / generator.SOURCE_NAME).read_bytes()
            and canonical(metadata) == (HERE / generator.METADATA_NAME).read_bytes(),
            "complete generated frontend source differs")
        old_raw = (root / "experiments/hia_compiler_owners_modular/frontend_bool_ops.hepta").read_bytes()
        rows = cases.cases()
        frozen = [{"name": row["name"], "wire_hex": row["wire"].hex(),
            "wire_sha256": sha256(row["wire"]).hexdigest(), "accepted": row["accepted"],
            "legacy": row["legacy"]} for row in rows]
        cases_raw = canonical(frozen)
        create(output / "cases.json", cases_raw)
        compiled = output / "compiled"
        compiled.mkdir(mode=0o700)
        seed, result["seed_receipt"] = build_seed(compiled)
        child_path = root / "tools/hia_selfhost_child.py"
        child_before = capture(child_path)

        def owned(command, folder):
            observed = run_owned(command, cwd=folder, env=dict(os.environ),
                stdout_path=folder / "stdout.raw", stderr_path=folder / "stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            create(folder / "owner-observed.json", canonical(observed))
            require(owner_completed(observed), "original 20+3 owner did not complete: " + folder.name)
            return observed

        def compile_image(label, compiler, source, image_format="flat-x86-64"):
            folder = output / label
            folder.mkdir(mode=0o700)
            before = capture(compiler)
            create(folder / "input.bin", source)
            request = {"format": image_format, "image": str(compiler), "image_sha256": pin(before[0])["sha256"],
                "source": str(folder / "input.bin"), "source_sha256": pin(source)["sha256"],
                "capacity": LIMIT, "workspace_size": LIMIT, "workspace_fill": 0, "output": str(folder / "output.bin")}
            create(folder / "request.json", canonical(request))
            owner = owned([sys.executable, "-I", "-S", "-B", str(child_path), str(folder / "request.json")], folder)
            receipt = json.loads((folder / "stdout.raw").read_bytes())
            data = (folder / "output.bin").read_bytes()
            size = receipt.get("core_u32")
            require(receipt.get("status") == "returned" and type(receipt.get("abi_status")) is int
                and receipt["abi_status"] == 0 and type(size) is int and 0 < size <= LIMIT
                and receipt.get("source_unchanged") is True and receipt.get("source_sha256") == pin(source)["sha256"]
                and receipt.get("image_sha256") == pin(before[0])["sha256"]
                and receipt.get("output_sha256") == pin(data)["sha256"]
                and receipt.get("forbidden_compiler_modules_loaded") == []
                and receipt.get("limits") == {"cpu_seconds": 10, "address_bytes": 256 << 20,
                    "core_dumpable": False, "stack_bytes": 8 << 20, "output_capacity": LIMIT, "workspace_bytes": LIMIT}
                and len(data) == LIMIT and data[size:] == b"\xa5" * (LIMIT - size)
                and capture(compiler) == before and capture(child_path) == child_before
                and (folder / "input.bin").read_bytes() == source, "complete frontend compilation/custody differs")
            image = compiled / (label + ".image.bin")
            create(image, data[:size])
            result["native_compile_calls"].append({"label": label, "input": pin(source), "image": pin(before[0]),
                "compiled": pin(data[:size]), "owner_observed": pin(canonical(owner)), "receipt": pin((folder / "stdout.raw").read_bytes())})
            return image

        compiler_source = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        first = compile_image("B1", seed, compiler_source, "seed-shared")
        second = compile_image("B2", first, compiler_source)
        require(first.read_bytes() == second.read_bytes(), "B1/B2 fixed point differs")
        old = compile_image("legacy-bool-frontend", second, old_raw)
        current = compile_image("import-effects-frontend", second, raw)

        implementation = capture(Path(__file__).resolve())
        magic = int.from_bytes(b"HIACMPC5", "little")
        from experiments.hia_compiler_modules_v5_workspace.owned_native import identity
        for profile, image in (("legacy-bool", old), ("import-effects", current)):
            folder = output / ("matrix-" + profile)
            folder.mkdir(mode=0o700)
            image_before = capture(image)
            wanted = {"schema": SCHEMA, "source_root": str(root), "profile": profile,
                "image": str(image), "image_sha256": pin(image_before[0])["sha256"],
                "cases": str(output / "cases.json"), "cases_sha256": pin(cases_raw)["sha256"],
                "implementation_sha256": pin(implementation[0])["sha256"],
                "budgets": dict(result["budgets_per_owner"])}
            request_raw = canonical(wanted)
            request_path = folder / "request.json"
            create(request_path, request_raw)
            owner = owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                "--child", str(request_path), "--request-sha256", pin(request_raw)["sha256"]], folder)
            child_raw = (folder / "native-result.json").read_bytes()
            observed = json.loads(child_raw)
            require(observed.get("schema") == SCHEMA and observed.get("status") == "FRONTEND_MATRIX_RETURNED"
                and observed.get("profile") == profile and observed.get("request_sha256") == pin(request_raw)["sha256"]
                and observed.get("image_sha256") == wanted["image_sha256"]
                and observed.get("cases_sha256") == wanted["cases_sha256"]
                and type(observed.get("completed_native_calls")) is int and observed["completed_native_calls"] == 23
                and len(observed["observations"]) == len(observed["results"]) == len(rows)
                and observed.get("retained_inputs_unchanged") is True
                and observed.get("compiled_subject_executed") is False, "whole original native frontend matrix required")
            matches = []
            for index, (case, call, returned) in enumerate(zip(rows, observed["observations"], observed["results"], strict=True)):
                require(returned["name"] == case["name"] and type(call["sequence"]) is int and call["sequence"] == index
                    and call["schema"] == "hepta.audit.explicit-workspace-native-call.v1"
                    and call["role"] == "frontend" and call["ABI"] == "classic-six-C-arguments"
                    and call["image_sha256"] == wanted["image_sha256"]
                    and call["source_sha256"] == pin(case["wire"])["sha256"]
                    and type(call["source_bytes"]) is int and call["source_bytes"] == len(case["wire"])
                    and type(call["core_u32"]) is int and 0 <= call["core_u32"] <= 0xffffffff
                    and type(returned["status"]) is int and returned["status"] == call["core_u32"]
                    and all(call[key] is True for key in ("actual_backings_disjoint", "full_RAX_zero_extended_u32",
                        "source_unchanged", "guards_unchanged", "RX_bytes_unchanged"))
                    and type(call["native_started_ns"]) is int and type(call["native_finished_ns"]) is int
                    and 0 < call["native_started_ns"] <= call["native_finished_ns"],
                    "original complete per-call native observation differs")
                stem = "call-" + str(index).zfill(3)
                require((folder / (stem + ".input.bin")).read_bytes() == case["wire"]
                    and json.loads((folder / (stem + ".observation.json")).read_bytes()) == call,
                    "raw original native call evidence differs")
                output_bytes = None
                for role in ("output", "workspace"):
                    name = "owned-workspace-" + str(index).zfill(3) + "-" + role + ".bin"
                    path = folder / name
                    require(call[role + "_storage"] == name and identity(path.lstat()) == call[role + "_identity"],
                        "actual retained backing identity differs")
                    backing = capture(path)[0]
                    require(type(call[role + "_bytes"]) is int and len(backing) == call[role + "_bytes"] + 32
                        and backing[:16] == b"\xa7" * 16 and backing[-16:] == b"\x7a" * 16
                        and pin(backing[16:-16])["sha256"] == call[role + "_sha256"],
                        "whole retained guarded backing differs")
                    if role == "output":
                        output_bytes = backing[16:-16]
                require(returned["output_sha256"] == pin(output_bytes)["sha256"], "returned output binding differs")
                accepted = case["accepted"] if profile == "import-effects" else case["legacy"]
                if accepted:
                    packet = expected_packet(case["wire"], magic)
                    require(call["core_u32"] == len(packet) and output_bytes[:len(packet)] == packet,
                        "actual HIA packet does not preserve the independently encoded exact import effects: " + case["name"])
                else:
                    require(call["core_u32"] == cases.ERROR, "original representation refusal differs: " + case["name"])
                matches.append({"name": case["name"], "accepted": accepted, "status": call["core_u32"],
                    "input": pin(case["wire"]), "whole_guarded_output": pin(output_bytes),
                    "independent_expected_packet_equal": accepted})
            require(capture(image) == image_before and (output / "cases.json").read_bytes() == cases_raw
                and (folder / "request.json").read_bytes() == request_raw
                and capture(Path(__file__).resolve()) == implementation, "matrix bound inputs changed")
            result["matrices"].append({"profile": profile, "native_calls": len(matches),
                "accepted": sum(item["accepted"] for item in matches), "refused": sum(not item["accepted"] for item in matches),
                "owner_observed": pin(canonical(owner)), "native_report": pin(child_raw), "cases": matches})
        require(len(result["native_compile_calls"]) == 4
            and [row["native_calls"] for row in result["matrices"]] == [23, 23]
            and [row["accepted"] for row in result["matrices"]] == [1, 9],
            "complete fixed frontend/native matrix differs")
        require(all(capture(path) == before for path, before in captures.items()),
                "complete source changed during the native frontend regression")
        result["source_unchanged"] = True
        result["status"] = "PASS"
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        result["wall_ns"] = time.monotonic_ns() - started
        create(output / "report.json", canonical(result))
        print(json.dumps({"status": result["status"], "report": str(output / "report.json"),
            "native_compile_calls": len(result["native_compile_calls"]),
            "frontend_native_calls": sum(row["native_calls"] for row in result["matrices"]),
            "error": result.get("error")}, sort_keys=True), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode interpreter required")
    if args.child is not None:
        require(args.compiler_root is None and args.output is None and type(args.request_sha256) is str
            and len(args.request_sha256) == 64 and all(c in "0123456789abcdef" for c in args.request_sha256),
            "closed original matrix child invocation required")
        child(args.child, args.request_sha256)
    else:
        require(args.compiler_root is not None and args.output is not None and args.request_sha256 is None,
                "explicit source root and fresh output required")
        run(args.compiler_root, args.output)


if __name__ == "__main__":
    main()
