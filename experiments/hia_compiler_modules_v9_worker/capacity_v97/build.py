"""Build the current complete v9 compiler through four source-bound HIA owners.

Each native stage retains wall20/CPU10/cleanup3, 256 MiB address space and
8 MiB stack. Original guarded outputs are reconciled before the next stage.
The final HIA-built CLI is consumed by the explicit ordinary-worker selector;
this does not replace the frozen v5 profile or claim whole-product closure.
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
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
LIMIT = policy.LIMIT
ROLES = {role: row[0] for role, row in policy.OWNER_ROLES.items()}
PACKER_SOURCES = {
    "bridge-packer": "experiments/hia_compiler_modules_v5_install/bridge_packer.hepta",
    "frontend": "examples/hia_bootstrap/core_json_frontend.hepta",
    "cli-packer": "examples/hia_bootstrap/core_json_cli_packer.hepta",
}


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def save(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o600)


def imports(root, folder):
    policy.require(root == ROOT, "builder source must be its own repository checkout")
    policy.require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "ambient native selector refused")
    sys.path.insert(0, str(root))
    for key in ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT"):
        os.environ[key] = str(folder)
    sys.path.insert(0, str(root / "experiments/hia_compiler_modules_v5"))
    from hepta.hia_module_import_scope import select_repository_namespaces, check_repository_imports
    select_repository_namespaces()
    from experiments.hia_compiler_modules_v5_workspace import owner_selection, compile_workspace
    check_repository_imports()
    import native_transport_v5
    return owner_selection, compile_workspace, native_transport_v5


def snapshot(root):
    policy.require(root == ROOT, "fixed source root required")
    raw, _captures = policy.capture_sources()
    return json.loads(raw)


def source_check(root, raw):
    policy.require(root == ROOT, "fixed source root required")
    current, captures = policy.capture_sources()
    policy.require(current == raw, "current source map changed")
    return captures


def reconcile_calls(folder, rows, selection):
    for row in rows:
        for role in ("output", "workspace"):
            policy.require(type(row["name"]) is str and Path(row["name"]).name == row["name"]
                and row[role + "_storage"] == "owned-cfg-" + row["name"] + "-" + role + ".bin",
                "original native mutable storage name differs")
            capture = selection.capture_file(folder / row[role + "_storage"], LIMIT + 32)
            dev, ino, mode, uid, gid, nlink, size, *_ = capture.identity
            identity = {"dev": dev, "ino": ino, "mode": mode, "uid": uid,
                        "gid": gid, "nlink": nlink, "size": size}
            policy.require(policy.same_json(identity, row[role + "_identity"]),
                           "original native mutable storage physical identity differs")
            raw = capture.raw
            policy.require(raw[:16] == b'\xa7' * 16 and raw[-16:] == b'z' * 16, "native installation invariant failed: raw[:16] == b'\\xa7' * 16 and raw[-16:] == b'z' * 16")
            policy.require(digest(raw[16:-16]) == row[role + '_sha256'], "native installation invariant failed: digest(raw[16:-16]) == row[role + '_sha256']")
            capture.recheck()


def dependencies(output):
    _selection, _observer, transport = imports(ROOT, output)
    from owned_compiler_adapter import OwnedCompiler
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    return transport.unpack_linked, transport.public_entry_symbol, OwnedCompiler, NativeHiaJsonImage


def reconcile_owned(directory, observations):
    selection, _observer, _transport = imports(ROOT, directory)
    reconcile_calls(directory, observations, selection)


def install_native(folder, linked, classic, image, abi, take, *, observe=None):
    from experiments.hia_compiler_modules_v5_install.generate_bridge import MAGIC, template
    from tools.generate_hia_core_json_cli import MAGIC as CLI_MAGIC
    from hepta.hia_program_selfhost import _inspect_executable
    _unpack, _symbol, OwnedCompiler, NativeHiaJsonImage = dependencies(folder)
    observations, paired, images = [], {}, {}

    def invoke(engine, name, source, capacity=LIMIT, workspace=LIMIT):
        started = time.monotonic_ns() if observe is not None else None
        row, out, work = engine.invoke(name, source, b"\xa5" * capacity, bytes(workspace))
        if observe is not None:
            observe(row, started, time.monotonic_ns())
        observations.append(row)
        return row, out, work

    for role, source_name in PACKER_SOURCES.items():
        raw = take(ROOT / source_name)
        left, left_out, left_work = invoke(classic, "reference-compile-" + role, raw)
        right, right_out, right_work = invoke(linked, "module-compile-" + role, raw)
        count = right["core_u32"]
        policy.require(0 < count <= LIMIT and left["core_u32"] == count
            and left_out == right_out and left_work == right_work
            and right_out[count:] == b"\xa5" * (LIMIT - count),
            "module/classic packer compilation differs: " + role)
        images[role] = right_out[:count]
        save(folder / (role + ".image.bin"), images[role])
        paired[role] = {"source_sha256": digest(raw), "image_sha256": digest(images[role]),
            "image_bytes": count, "full_output_equal": True, "full_workspace_equal": True,
            "reference_observation": len(observations) - 2,
            "module_observation": len(observations) - 1}
    packer = OwnedCompiler(folder,
        NativeHiaJsonImage(images["bridge-packer"], digest(images["bridge-packer"])), images["bridge-packer"])
    bridge_frame = struct.pack("<4Q", MAGIC, len(image), abi["callable_offset"], 0) + image
    save(folder / "bridge.frame.bin", bridge_frame)
    packed, packed_out, _work = invoke(packer, "native-bridge-pack", bridge_frame)
    prefix, holes = template()
    expected = bytearray(prefix)
    struct.pack_into("<i", expected, holes["call_displacement"],
                     len(prefix) + abi["callable_offset"] - holes["call_displacement"] - 4)
    adapted = packed_out[:packed["core_u32"]]
    policy.require(packed["core_u32"] == len(prefix) + len(image)
        and adapted == bytes(expected) + image
        and packed_out[len(adapted):] == b"\xa5" * (LIMIT - len(adapted)),
        "native HIA bridge packer output differs")
    save(folder / "adapted-compiler.image.bin", adapted)
    bridge = OwnedCompiler(folder, NativeHiaJsonImage(adapted, digest(adapted)), adapted)
    sample = take(ROOT / "examples/hia_bootstrap/bytesum.hepta")
    pairs = []
    for name, source, capacity, workspace in (
        ("valid_sample", sample, LIMIT, LIMIT), ("invalid_source", b"not HIA", LIMIT, LIMIT),
        ("short_output", sample, 16, LIMIT), ("short_workspace", sample, LIMIT, LIMIT - 1)):
        left, left_out, left_work = invoke(linked, "slot-" + name, source, capacity, workspace)
        right, right_out, right_work = invoke(bridge, "bridge-" + name, source, capacity, workspace)
        policy.require(left["core_u32"] == right["core_u32"] and left_out == right_out
            and left_work == right_work, "classic bridge differs from true slot entry: " + name)
        if name == "short_output":
            policy.require(right["core_u32"] == 0xfffffffe and right_out == b"\xa5" * capacity,
                           "short capacity result or output differs")
        pairs.append({"case": name, "core_u32": right["core_u32"], "full_output_equal": True,
                      "full_workspace_equal": True, "output_sha256": digest(right_out)})
    cli_packer = OwnedCompiler(folder,
        NativeHiaJsonImage(images["cli-packer"], digest(images["cli-packer"])), images["cli-packer"])
    cli_frame = struct.pack("<4Q", CLI_MAGIC, len(images["frontend"]), len(adapted), 1)
    cli_frame += images["frontend"] + adapted
    policy.require(len(cli_frame) <= LIMIT, "original native CLI frame limit exceeded")
    save(folder / "cli.frame.bin", cli_frame)
    packed, packed_out, _work = invoke(cli_packer, "native-cli-pack", cli_frame)
    policy.require(0 < packed["core_u32"] <= LIMIT, "HIA CLI packer rejected its frame")
    cli = packed_out[:packed["core_u32"]]
    _inspect_executable(cli)
    policy.require(packed_out[len(cli):] == b"\xa5" * (LIMIT - len(cli)),
                   "HIA CLI packer wrote beyond its returned extent")
    save(folder / "hia-core-json", cli)
    return {"paired_images": paired, "bridge_pairs": pairs, "module_entry": abi,
        "bridge_prefix_bytes": len(prefix), "compiler_image_sha256": digest(adapted),
        "cli_sha256": digest(cli), "cli_bytes": len(cli)}, observations


def reconcile_installation(folder, native, selection):
    rows = native["observations"]
    products = {"bridge-packer.image.bin": 1, "frontend.image.bin": 3,
        "cli-packer.image.bin": 5, "adapted-compiler.image.bin": 6, "hia-core-json": 15}
    for name, index in products.items():
        product = selection.capture_file(folder / name, LIMIT)
        row = rows[index]
        output = selection.capture_file(folder / row["output_storage"], LIMIT + 32)
        policy.require(type(row["core_u32"]) is int and row["core_u32"] == len(product.raw)
            and output.raw[16:16 + len(product.raw)] == product.raw
            and output.raw[16 + len(product.raw):-16] == b"\xa5" * (LIMIT - len(product.raw)),
            "installation artifact differs from the original native output prefix: " + name)
        product.recheck()
        output.recheck()


def publish_installation(output, summary, seed):
    from hepta.hia_program_selfhost import manifest_value
    install = output / "installation-files"
    install.mkdir(mode=0o700)
    raw_files = {"source-map.json": policy._read(output / "source-before.json", LIMIT).raw,
        "build-observations.json": canonical(summary), "cold-report.json": seed["cold-report.json"],
        "cold-compiler.image.bin": seed["compiler.image.bin"]}
    for name in ("compiled.linked", *(f"module-{i:03d}.o" for i in range(4))):
        raw_files[name] = policy._read(output / "compiler" / name, LIMIT).raw
    for role in ROLES:
        raw_files[role + "-owner.image.bin"] = policy._read(output / "owners" / (role + ".image.bin"), LIMIT).raw
    for stage in policy.STAGE_CALLS:
        for target, source in (("-owner.json", "owner.json"), ("-native.json", "native-result.json"),
                               ("-request.json", "request.json")):
            raw_files[stage + target] = policy._read(output / stage / source, LIMIT).raw
    for name in ("bridge-packer.image.bin", "frontend.image.bin", "cli-packer.image.bin",
                 "adapted-compiler.image.bin", "hia-core-json"):
        raw_files[name] = policy._read(output / "installation" / name, LIMIT).raw
    policy.require(set(raw_files) == set(policy.IMAGE_FILES + policy.RECORD_FILES), "publication inventory differs")
    files = {}
    for name, raw in raw_files.items():
        policy.require(len(raw) <= LIMIT, "installation artifact exceeds original one-MiB bound")
        save(install / name, raw)
        files[name] = {"bytes": len(raw), "sha256": digest(raw)}
    (install / "hia-core-json").chmod(0o700)
    source_map = json.loads(raw_files["source-map.json"])["files"]
    base = manifest_value(install / "hia-core-json",
        compiler_sha256=files["adapted-compiler.image.bin"]["sha256"],
        frontend_sha256=files["frontend.image.bin"]["sha256"],
        packer_sha256=files["cli-packer.image.bin"]["sha256"], cold_report_sha256=None,
        source_sha256={name: source_map[name]["sha256"] for name in policy.LEGACY_SOURCES})
    base_raw = canonical(base)
    save(install / "compiler-manifest.json", base_raw)
    manifest = {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.TARGET,
        "qualification": "development", "source_map_sha256": digest(raw_files["source-map.json"]),
        "compiler_manifest_sha256": digest(base_raw), "files": files}
    manifest_raw = canonical(manifest)
    path = install / "module-manifest.json"
    save(path, manifest_raw)
    selected = policy.ModuleV9CapacityV97Selection(path, digest(manifest_raw))
    result = {"status": "CURRENT_V9_CAPACITY_V97_MODULE_WORKER_INSTALLATION_PUBLISHED", "manifest": str(path),
        "manifest_sha256": digest(manifest_raw), "producer": selected.identity(),
        "native_calls": sum(policy.STAGE_CALLS.values()), "original_owned_storage_reconciled_after_ECHILD": True}
    save(output / "installation-result.json", canonical(result))
    print(json.dumps(result, sort_keys=True), flush=True)


def child(args):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    root, folder = args.root.resolve(strict=True), args.output.resolve(strict=True)
    policy.require(Path.cwd() == folder, 'native installation invariant failed: Path.cwd() == folder')
    selection, observer, transport = imports(root, folder)
    request = selection.capture_file(folder / "request.json", 65536)
    policy.require(digest(request.raw) == args.request_sha256, 'native installation invariant failed: digest(request.raw) == args.request_sha256')
    value = json.loads(request.raw)
    source_map = selection.capture_file(folder.parent / "source-before.json", 1 << 20)
    policy.check_request(value, args.child, digest(source_map.raw))
    source_captures = source_check(root, source_map.raw)
    captures = [request, source_map]

    def take(path, expected=None, bound=LIMIT):
        item = selection.capture_file(path, bound)
        if expected is not None:
            policy.require(digest(item.raw) == expected, 'native installation invariant failed: digest(item.raw) == expected')
        captures.append(item)
        return item.raw

    class CurrentSelection:
        capture_file = staticmethod(selection.capture_file)
        ROLES = policy.OWNER_ROLES

    for stage, pin in value["prior"].items():
        previous = folder.parent / stage
        row = json.loads(take(previous / "stage-proof.json", pin, 65536))
        original = json.loads(take(previous / "native-result.json", row["native_report_sha256"]))
        owner_raw = take(previous / "owner.json", row["owner"]["receipt_sha256"])
        policy.check_stage(row, original, owner_raw)
        prior_request = json.loads(take(previous / "request.json", row["request_sha256"], 65536))
        policy.check_request(prior_request, stage, digest(source_map.raw))
        policy.require(row["stage"] == stage, "prior stage identity differs")
        if stage == "compiler":
            observer.reconcile_mutable_files(previous, original, CurrentSelection)
            from experiments.hia_word64_consumers.word64_products import reconcile_compiled_result
            workspace = take(folder.parent / "compiler.workspace.json", prior_request["workspace_sha256"], 8 << 20)
            policy.require(reconcile_compiled_result(previous, original, CurrentSelection,
                transport, "f0", workspace) == 10, "current module product custody differs")
        else:
            reconcile_calls(previous, original["observations"], selection)
        if stage == "owners":
            policy.require(policy.same_json(original["result"], {"owners": policy.owner_specs()}),
                           "source-built owner result differs")
            for role, spec in policy.owner_specs().items():
                raw = take(previous / (role + ".image.bin"), spec["sha256"])
                call = next(item for item in original["observations"] if item["name"] == role)
                guarded = selection.capture_file(previous / call["output_storage"], LIMIT + 32).raw
                policy.require(len(raw) == call["core_u32"] == spec["bytes"]
                    and guarded[16:16 + len(raw)] == raw, "owner differs from its original native output")

    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from owned_compiler_adapter import OwnedCompiler
    observations = []
    result = None
    if args.child == "owners":
        from experiments.hia_compiler_modules_v5_workspace.owner_build import validate_compiler_input
        seed = {name: take(folder.parent / "seed" / name, value["seed_files"][name],
                          (64 << 20) if name == "cold-qualification.json" else (8 << 20))
                for name in value["seed_files"]}
        validate_compiler_input(seed)
        image = seed["compiler.image.bin"]
        policy.require(len(image) == policy.COLD_IMAGE_BYTES and digest(image) == policy.COLD_IMAGE_SHA,
                       "current-source cold compiler image differs")
        compiler = OwnedCompiler(folder, NativeHiaJsonImage(image, digest(image)), image)
        products = {}
        for role, path in ROLES.items():
            source = take(root / path, value["sources"][role])
            row, out, _work = compiler.invoke(role, source, b"\xa5" * LIMIT, bytes(LIMIT))
            policy.require(0 < row['core_u32'] <= LIMIT, "native installation invariant failed: 0 < row['core_u32'] <= LIMIT")
            product = out[:row["core_u32"]]
            policy.require(out[len(product):] == b'\xa5' * (LIMIT - len(product)), "native installation invariant failed: out[len(product):] == b'\\xa5' * (LIMIT - len(product))")
            save(folder / (role + ".image.bin"), product)
            observations.append(row)
            products[role] = {"source": path, "source_sha256": digest(source),
                              "bytes": len(product), "sha256": digest(product)}
        policy.require(policy.same_json(products, policy.owner_specs()), "current native owner products differ")
        result = {"owners": products}
    elif args.child == "compiler":
        from experiments.hia_word64_consumers import word64_pipeline as pipeline
        from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler
        images = {role: take(folder.parent / "owners" / (role + ".image.bin"), spec["sha256"])
                  for role, spec in value["owners"].items()}
        policy.require(set(images) == set(ROLES), 'native installation invariant failed: set(images) == set(ROLES)')
        workspace = take(folder.parent / "compiler.workspace.json", value["workspace_sha256"], 8 << 20)

        class SourceBuiltOwner(OwnedFlatCompiler):
            def __init__(self, role):
                policy.require(role in policy.OWNER_ROLES, "fixed source-built owner role required")
                image = images[role]
                spec = value["owners"][role]
                policy.require(policy.same_json(spec, policy.owner_specs()[role]),
                               "source-built owner role/source/image/size binding differs")
                policy.require(spec['source'] == ROLES[role], "native installation invariant failed: spec['source'] == ROLES[role]")
                policy.require(spec['source_sha256'] == digest(take(root / ROLES[role])), "native installation invariant failed: spec['source_sha256'] == digest(take(root / ROLES[role]))")
                policy.require(len(image) == spec['bytes'] and digest(image) == spec['sha256'], "native installation invariant failed: len(image) == spec['bytes'] and digest(image) == spec['sha256']")
                self.folder, self.role, self.image, self.observations = folder, role, image, observations
                self.loaded = NativeHiaJsonImage(image, digest(image))
                self.address = ctypes.cast(self.loaded._entry, ctypes.c_void_p).value
                policy.require(self.address and ctypes.string_at(self.address, len(image)) == image, 'native installation invariant failed: self.address and ctypes.string_at(self.address, len(image)) == image')

        events = []
        result = pipeline._compile_with_owner_factory(workspace, "f0", folder, transport,
            observations, events, lambda: {role: SourceBuiltOwner(role) for role in ROLES})
        result["events"] = events
    elif args.child in ("successor", "installation"):
        from tools.qualify_hia_selfhost import mutate_compiler
        payload = take(folder.parent / "compiler" / "compiled.linked", value["payload_sha256"], 8 << 20)
        objects = tuple(take(folder.parent / "compiler" / ("module-" + str(i).zfill(3) + ".o"),
                             value["objects"][i]) for i in range(4))
        image, _descriptor, abi = transport.unpack_linked(payload, objects, transport.public_entry_symbol("f0"))
        policy.require(len(image) == policy.IMAGE_BYTES and digest(image) == policy.IMAGE_SHA
            and abi["callable_offset"] == policy.ENTRY_OFFSET, "current module callable entry differs")
        linked = OwnedCompiler(folder, NativeHiaJsonImage(image, digest(image)), image,
                               entry_offset=abi["callable_offset"])
        reference = take(folder.parent / "seed" / "compiler.image.bin", value["compiler_sha256"])
        classic = OwnedCompiler(folder, NativeHiaJsonImage(reference, digest(reference)), reference)
        complete = take(root / "examples/hia_bootstrap/selfhost.hepta", value["complete_source_sha256"])
        if args.child == "installation":
            result, observations = install_native(folder, linked, classic, image, abi, take)
        else:
            rows = []
            cases = (("complete-v9", complete), ("modified-v9", mutate_compiler(complete)),
                     ("sample", take(root / "examples/hia_bootstrap/bytesum.hepta")),
                     ("malformed", b"hia-asm.v1 hepta.hia.program.v9\n"))
            for label, source in cases:
                left, left_out, left_work = linked.invoke(label + "-module", source, b"\xa5" * LIMIT, bytes(LIMIT))
                right, right_out, right_work = classic.invoke(label + "-classic", source, b"\xa5" * LIMIT, bytes(LIMIT))
                observations.extend((left, right))
                policy.require(left["core_u32"] == right["core_u32"] and left_out == right_out
                    and left_work == right_work, "full current module successor differs from cold compiler")
                if label == "complete-v9":
                    policy.require(left["core_u32"] == len(reference) and left_out[:len(reference)] == reference,
                                   "module successor did not reproduce current cold B3")
                rows.append({"case": label, "status": left["core_u32"], "full_output_equal": True,
                             "full_workspace_equal": True, "output_sha256": digest(left_out)})
            result = {"paired": rows, "entry": abi, "current_full_source_reproduced_cold_B3": True}
    else:
        raise ValueError("unknown stage")
    for item in captures:
        item.recheck()
    for item in source_captures:
        policy.require(policy._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "original child source custody changed")
    source_check(root, source_map.raw)
    save(folder / "native-result.json", canonical({"schema": policy.NATIVE_SCHEMA,
        "stage": args.child, "result": result,
        "observations": observations, "completed_native_calls": len(observations),
        "source_unchanged": True, "request_sha256": args.request_sha256}))


def parent(args):
    policy.require(args.cold is not None and type(args.expected_head) is str
        and len(args.expected_head) == 40 and all(c in "0123456789abcdef" for c in args.expected_head),
        "explicit current cold report and exact public source HEAD required")
    root, output = args.root.resolve(strict=True), args.output.resolve()
    policy.require(output != root and root not in output.parents, 'native installation invariant failed: output != root and root not in output.parents')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    selection, observer, transport = imports(root, output)
    from experiments.hia_compiler_modules_v5_workspace.owner_build import compiler_inputs
    from experiments.hia_word64_consumers.word64_partition_binding import partition, bind_partition
    from experiments.hia_word64_consumers.word64_products import reconcile_compiled_result
    from tools.hia_selfhost_process_owner import run_owned
    from tools.qualify_hia_capability_trace import checkout_identity
    checkout = checkout_identity(args.expected_head, required_sources=policy.source_paths())
    cold = args.cold.resolve(strict=True)
    cold_doc = json.loads(policy._read(cold, 8 << 20).raw)
    compiler = Path(cold_doc["nested_report"]).parent / "qualification.evidence/B3.image.bin"
    seed, seed_captures = compiler_inputs(compiler, cold)
    before_raw, original_sources = policy.capture_sources()
    before = json.loads(before_raw)
    save(output / "source-before.json", before_raw)
    seed_folder = output / "seed"; seed_folder.mkdir(mode=0o700)
    for name, raw in seed.items():
        save(seed_folder / name, raw)
    complete = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    workspace, facts = partition(complete, "compiler", 4)
    bind_partition(workspace, facts, "compiler", 4)
    save(output / "compiler.workspace.json", workspace)
    save(output / "compiler.partition.json", facts)
    summary = {"schema": policy.BUILD_SCHEMA, "status": "HOLD",
        "head": subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
        "script_sha256": digest(Path(__file__).read_bytes()), "source_checkout": checkout, "stages": [],
        "source_map_sha256": digest(before_raw), "cold_report_sha256": digest(seed["cold-report.json"]),
        "compiler_source_sha256": digest(complete), "scope": policy.installation_scope()}

    def run(stage, extra):
        folder = output / stage; folder.mkdir(mode=0o700)
        prior = {name: digest((output / name / "stage-proof.json").read_bytes())
                 for name in policy.PRIOR_STAGES[stage]}
        request = {"schema": policy.REQUEST_SCHEMA, "profile": policy.PROFILE, "stage": stage,
            "root": str(root), "source_map_sha256": digest(before_raw), "prior": prior, **extra}
        policy.check_request(request, stage, digest(before_raw))
        raw = canonical(request); save(folder / "request.json", raw)
        started = time.monotonic()
        owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
            "--root", str(root), "--output", str(folder), "--child", stage, "--request-sha256", digest(raw)],
            cwd=folder, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
            stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
            receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
        row = {"stage": stage, "elapsed_seconds": time.monotonic() - started, "owner": owner}
        summary["stages"].append(row)
        policy.require(policy.completed_owner(owner), "original native owner budget or cleanup did not complete")
        native_raw = policy._read(folder / "native-result.json", LIMIT).raw
        native = json.loads(native_raw)
        row["completed_native_calls"] = native["completed_native_calls"]
        row["native_report_sha256"] = digest(native_raw)
        row["request_sha256"] = digest(raw)
        policy.check_stage(row, native, policy._read(folder / "owner.json", LIMIT).raw)
        save(folder / "stage-proof.json", canonical(row))
        return folder, native

    try:
        folder, owners = run("owners", {"seed_files": {n: digest(v) for n, v in seed.items()},
            "sources": {role: digest((root / name).read_bytes()) for role, name in ROLES.items()}})
        policy.require(owners['completed_native_calls'] == 4, "native installation invariant failed: owners['completed_native_calls'] == 4")
        reconcile_calls(folder, owners["observations"], selection)
        selected = owners["result"]["owners"]
        policy.require(policy.same_json(selected, policy.owner_specs()), "exact current owner roles required")
        for role, spec in selected.items():
            raw = (folder / (role + ".image.bin")).read_bytes()
            row = next(row for row in owners["observations"] if row["name"] == role)
            guarded = selection.capture_file(folder / row["output_storage"], LIMIT + 32).raw
            policy.require(len(raw) == spec['bytes'] == row['core_u32'] and digest(raw) == spec['sha256'], "native installation invariant failed: len(raw) == spec['bytes'] == row['core_u32'] and digest(raw) == spec['sha256']")
            policy.require(guarded[16:16 + len(raw)] == raw, 'native installation invariant failed: guarded[16:16 + len(raw)] == raw')
        folder, compiled = run("compiler", {"owners": selected, "workspace_sha256": digest(workspace)})

        class CurrentSelection:
            capture_file = staticmethod(selection.capture_file)
            ROLES = {role: (spec["source"], spec["source_sha256"], spec["sha256"], spec["bytes"])
                     for role, spec in selected.items()}

        observer.reconcile_mutable_files(folder, compiled, CurrentSelection)
        policy.require(reconcile_compiled_result(folder, compiled, CurrentSelection, transport, 'f0', workspace) == 10, "native installation invariant failed: reconcile_compiled_result(folder, compiled, CurrentSelection, transport, 'f0', workspace) == 10")
        successor_inputs = {"payload_sha256": compiled["result"]["linked_payload_sha256"],
            "objects": [row["object_sha256"] for row in compiled["result"]["modules"]],
            "compiler_sha256": digest(seed["compiler.image.bin"]), "complete_source_sha256": digest(complete)}
        folder, successor = run("successor", successor_inputs)
        policy.require(successor['completed_native_calls'] == 8, "native installation invariant failed: successor['completed_native_calls'] == 8")
        reconcile_calls(folder, successor["observations"], selection)
        folder, installed = run("installation", successor_inputs)
        reconcile_calls(folder, installed["observations"], selection)
        reconcile_installation(folder, installed, selection)
        summary.update(status="CURRENT_V9_CAPACITY_V97_MODULE_WORKER_INSTALLATION_PASS", owners=selected,
            compiled=compiled["result"], successor=successor["result"], installation=installed["result"])
    finally:
        for item in seed_captures:
            item.recheck()
        for item in original_sources:
            policy.require(policy._read(item.path, policy.SOURCE_FILE_LIMIT) == item, "original parent source custody changed")
        policy.require(checkout_identity(args.expected_head, required_sources=policy.source_paths()) == checkout, "source checkout changed")
        after = snapshot(root)
        save(output / "source-after.json", canonical(after))
        policy.require(before == after, 'native installation invariant failed: before == after')
        summary["source_unchanged"] = True
        save(output / "report.json", canonical(summary))
        print(json.dumps({key: summary[key] for key in ("status", "head", "source_unchanged")}), flush=True)
    publish_installation(output, summary, seed)


if __name__ == "__main__":
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError("isolated, unoptimized builder without bytecode writes required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cold", type=Path)
    parser.add_argument("--expected-head")
    parser.add_argument("--child", choices=tuple(policy.STAGE_CALLS))
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    child(args) if args.child else parent(args)
