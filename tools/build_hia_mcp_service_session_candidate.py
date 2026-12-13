"""Compose a session-only MCP service candidate with the original HIA packer.

This explicit development product is not an ordinary release or installation.
Every other role remains byte-identical to the complete pinned prior service.
The separate HIA controller-delivery checker consumes frame plus final ELF.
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
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.qualify_hia_mcp_whole_wire_admission import Image, pin, source_paths


def digest(raw):
    return sha256(raw).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def native_call(request_path):
    request_raw = request_path.read_bytes()
    request = json.loads(request_raw)
    if set(request) != {"image", "image_sha256", "input", "input_sha256", "capacity", "workspace", "output", "receipt"}:
        raise ValueError("unknown candidate native-call field")
    for field, limit in (("capacity", 67108864), ("workspace", 1048576)):
        if type(request[field]) is not int or not 1 <= request[field] <= limit:
            raise ValueError("candidate native-call buffer exceeds its declared profile")
    image_path, input_path = Path(request["image"]), Path(request["input"])
    image, raw = image_path.read_bytes(), input_path.read_bytes()
    if (not 0 < len(image) <= 1048576 or not 0 < len(raw) <= 67108864
            or digest(image) != pin(request["image_sha256"]) or digest(raw) != pin(request["input_sha256"])):
        raise ValueError("native-call complete image/input differs")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    loaded = Image(image)
    source = ctypes.create_string_buffer(raw)
    capacity, workspace = request["capacity"], request["workspace"]
    output = ctypes.create_string_buffer(capacity + 64)
    scratch = ctypes.create_string_buffer(workspace + 64)
    guard = b"\xa7" * 64
    ctypes.memmove(ctypes.addressof(output) + capacity, guard, 64)
    ctypes.memmove(ctypes.addressof(scratch) + workspace, guard, 64)
    try:
        result = loaded.entry(source, len(raw), output, capacity, scratch, workspace)
        loaded.verify()
        if not 0 < result <= capacity:
            raise ValueError("native packer/checker refused the input: " + str(result))
        if (source.raw[:len(raw)] != raw
                or ctypes.string_at(ctypes.addressof(output) + capacity, 64) != guard
                or ctypes.string_at(ctypes.addressof(scratch) + workspace, 64) != guard
                or image_path.read_bytes() != image or input_path.read_bytes() != raw
                or request_path.read_bytes() != request_raw):
            raise ValueError("native call's original bytes or buffer tails changed")
        forbidden = sorted(name for name in sys.modules if name == "hepta" or name.startswith("hepta.")
                           or name.startswith("tools.generate_") or name == "tools.qualify_hia_selfhost")
        if forbidden:
            raise ValueError("native pack/check process imported a source translator")
        produced = ctypes.string_at(ctypes.addressof(output), result)
        Path(request["output"]).write_bytes(produced)
        record = {"schema": "hepta.hia.mcp-service-candidate-native-call.v1",
                  "result_u64": result, "input_bytes": len(raw), "input_sha256": digest(raw),
                  "image_bytes": len(image), "image_sha256": digest(image),
                  "output_sha256": digest(produced), "complete_rx_before_after": True,
                  "original_inputs_and_tail_guards_unchanged": True,
                  "forbidden_compiler_modules_loaded": forbidden,
                  "capacity": capacity, "workspace": workspace,
                  "cpu_seconds": 10, "address_bytes": 512 << 20, "stack_bytes": 8 << 20}
        write_json(Path(request["receipt"]), record)
        return record
    finally:
        loaded.close()


def expected_prefix(template, holes, roles, parts):
    expected = bytearray(template)
    size = len(template) + sum(len(parts[name]) for name in roles)
    struct.pack_into("<QQ", expected, 96, size, size)
    at = len(template)
    for name in roles:
        struct.pack_into("<i", expected, holes[name], at - holes[name] - 4)
        at += len(parts[name])
    for name in ("bridge", "audit"):
        struct.pack_into("<I", expected, holes[name + "_size"], len(parts[name]))
        start = holes[name + "_pin"]
        expected[start:start + 32] = sha256(parts[name]).digest()
    return bytes(expected)


def extract_original(raw, template, holes, roles):
    starts = [holes[name] + 4 + struct.unpack_from("<i", raw, holes[name])[0] for name in roles]
    if starts[0] != len(template) or starts != sorted(set(starts)) or not starts[-1] < len(raw):
        raise ValueError("original role boundaries differ from the closed service template")
    parts = {name: raw[start:end] for name, start, end in zip(roles, starts, starts[1:] + [len(raw)])}
    if expected_prefix(template, holes, roles, parts) != raw[:len(template)]:
        raise ValueError("complete original prefix, extents, embedded pins or role calls differ")
    return parts


def build(compiler, compiler_sha256, original_service, original_sha256, component_manifest, output):
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_mcp_service as service
    from tools import generate_hia_native_controller_release as delivery
    from tools.qualify_hia_selfhost import compile_stage
    from tools.hia_selfhost_process_owner import run_owned
    if output.exists():
        raise ValueError("candidate product requires a new private output directory")
    compiler_raw, original_raw = compiler.read_bytes(), original_service.read_bytes()
    manifest_raw = component_manifest.read_bytes()
    if digest(compiler_raw) != pin(compiler_sha256) or digest(original_raw) != pin(original_sha256):
        raise ValueError("explicit compiler or original service pin differs")
    manifest = json.loads(manifest_raw)
    if (manifest.get("schema") != "hepta.hia.mcp-whole-wire-component-build.v1"
            or manifest["compiler_sha256"] != compiler_sha256
            or set(manifest["components"]) != {"sdk", "stdio", "http"}):
        raise ValueError("component build does not match this producer")
    paths = source_paths(manifest.get("sdk_profile"))
    component_images, source_inputs = {}, {}
    for role, row in manifest["components"].items():
        if (row["source_path"] != paths[role]
                or Path(row["image_path"]).name != row["image_path"]):
            raise ValueError("component image must be one local filename")
        image = (component_manifest.parent / row["image_path"]).read_bytes()
        source = (ROOT / row["source_path"]).read_bytes()
        if (len(image) != row["image_bytes"] or digest(image) != row["image_sha256"]
                or len(source) != row["source_bytes"] or digest(source) != row["source_sha256"]):
            raise ValueError("complete captured component input differs")
        component_images[role] = image
        source_inputs[row["source_path"]] = source
    template, holes = service.template()
    original_parts = extract_original(original_raw, template, holes, service.ROLES)
    if original_parts["sdk_request"] != component_images["sdk"]:
        raise ValueError("independently compiled SDK is not the original service SDK")
    parts = {**original_parts, "session": component_images["stdio"]}
    if parts["session"] == original_parts["session"]:
        raise ValueError("this candidate must contain the explicit changed session")
    authored = {
        "examples/hia_bootstrap/mcp_service_packer.hepta":
            render_assembly(service.document(service.packer_source(), "mcp_service_packer")).encode(),
        "examples/hia_bootstrap/native_controller_delivery.hepta":
            render_assembly(service.document(delivery.delivery_source(delivery.specifications()), "native_controller_delivery")).encode(),
    }
    for path, raw in authored.items():
        if (ROOT / path).read_bytes() != raw:
            raise ValueError("original packer/delivery source differs from its normal author")
        source_inputs[path] = raw
    author_files = {str(Path(module.__file__).resolve().relative_to(ROOT)):
                    Path(module.__file__).read_bytes()
                    for name, module in tuple(sys.modules.items())
                    if (name == "hepta" or name.startswith(("hepta.", "tools.")))
                    and getattr(module, "__file__", None)
                    and Path(module.__file__).resolve().is_relative_to(ROOT)}
    author_files[Path(__file__).relative_to(ROOT).as_posix()] = Path(__file__).read_bytes()
    output.mkdir(mode=0o700, parents=True)
    producer_records, images = {}, {}
    for name, path in (("packer", "examples/hia_bootstrap/mcp_service_packer.hepta"),
                       ("delivery", "examples/hia_bootstrap/native_controller_delivery.hepta")):
        images[name], receipt = compile_stage(output, name, compiler, source_inputs[path])
        producer_records[name] = {"source_path": path, "source_sha256": digest(source_inputs[path]),
                                  "native_compile_receipt": receipt}

    def call(name, image, raw, capacity, workspace):
        input_path = output / (name + ".input.bin")
        input_path.write_bytes(raw)
        output_path = output / (name + ".output.bin")
        receipt_path = output / (name + ".native.json")
        request_path = output / (name + ".request.json")
        request = {"image": str(image), "image_sha256": digest(image.read_bytes()),
                   "input": str(input_path), "input_sha256": digest(raw),
                   "capacity": capacity, "workspace": workspace,
                   "output": str(output_path), "receipt": str(receipt_path)}
        write_json(request_path, request)
        command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "invoke", "--request", str(request_path)]
        owner = run_owned(command, cwd=ROOT, env=dict(os.environ),
                          stdout_path=output / (name + ".stdout"), stderr_path=output / (name + ".stderr"),
                          receipt_path=output / (name + ".owner.json"), qualification_seconds=120, cleanup_seconds=3)
        if (owner.get("status") != "OWNED_PROCESS_COMPLETED" or owner.get("returncode") != 0
                or owner.get("cleanup", {}).get("complete") is not True):
            raise ValueError({"native_candidate_call_failed": name, "owner": owner})
        result = json.loads(receipt_path.read_bytes())
        observed = output_path.read_bytes()
        if (result["input_sha256"] != digest(raw) or result["image_sha256"] != request["image_sha256"]
                or result["result_u64"] != len(observed) or result["output_sha256"] != digest(observed)):
            raise ValueError("original native-call receipt and full output differ")
        return observed, {"owner": owner, "native": result}

    wire = (b"HIAMSP03" + b"".join(struct.pack("<Q", len(parts[name])) for name in service.ROLES)
            + sha256(parts["bridge"]).digest() + sha256(parts["audit"]).digest()
            + b"".join(parts[name] for name in service.ROLES))
    expected = expected_prefix(template, holes, service.ROLES, parts) + b"".join(parts[name] for name in service.ROLES)
    candidate, pack_record = call("pack", images["packer"], wire, len(expected), 65536)
    if candidate != expected:
        raise ValueError("HIA packer output differs from the entire independent expected ELF")
    candidate_parts = extract_original(candidate, template, holes, service.ROLES)
    if candidate_parts != parts or any(candidate_parts[name] != original_parts[name] for name in service.ROLES if name != "session"):
        raise ValueError("an unchanged role or candidate session body differs")
    check_wire = b"HIANCD01" + struct.pack("<3Q", 4, len(wire), len(candidate)) + wire + candidate
    accepted, check_record = call("delivery-check", images["delivery"], check_wire, 8, 65536)
    if accepted != b"HIAOKD01":
        raise ValueError("independent HIA complete-delivery check did not accept")
    if (compiler.read_bytes() != compiler_raw or original_service.read_bytes() != original_raw
            or component_manifest.read_bytes() != manifest_raw
            or any((ROOT / path).read_bytes() != raw for path, raw in source_inputs.items())
            or any((ROOT / path).read_bytes() != raw for path, raw in author_files.items())
            or any((component_manifest.parent / manifest["components"][name]["image_path"]).read_bytes() != raw
                   for name, raw in component_images.items())):
        raise ValueError("complete candidate provenance changed during construction")
    product = output / "hia-mcp-service"
    product.write_bytes(candidate)
    product.chmod(0o500)
    report = {"schema": "hepta.hia.mcp-service-session-candidate.v1", "passed": True,
              "original_service": {"bytes": len(original_raw), "sha256": original_sha256},
              "candidate_service": {"file": product.name, "bytes": len(candidate), "sha256": digest(candidate)},
              "component_manifest_sha256": digest(manifest_raw), "compiler_sha256": compiler_sha256,
              "sdk_profile": manifest["sdk_profile"],
              "roles": {name: {"original_bytes": len(original_parts[name]), "original_sha256": digest(original_parts[name]),
                                "candidate_bytes": len(parts[name]), "candidate_sha256": digest(parts[name]),
                                "unchanged": parts[name] == original_parts[name]} for name in service.ROLES},
              "unchanged_roles": 23, "changed_roles": ["session"],
              "source_inputs": {path: digest(raw) for path, raw in sorted(source_inputs.items())},
              "author_sources": {path: digest(raw) for path, raw in sorted(author_files.items())},
              "native_producers": producer_records, "native_packer": pack_record,
              "native_delivery_checker": check_record,
              "independent_full_prefix_and_all_bodies_equal": True,
              "whole_candidate_service_executed": False, "http_whole_product_built": False,
              "ordinary_release_qualified": False, "new_sources_in_prior_cold_qualification": False,
              "whole_mcp_server_qualified": False, "original_installation_changed": False}
    write_json(output / "qualification.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    invoke = sub.add_parser("invoke")
    invoke.add_argument("--request", type=Path, required=True)
    producer = sub.add_parser("build")
    producer.add_argument("--compiler", type=Path, required=True)
    producer.add_argument("--compiler-sha256", required=True)
    producer.add_argument("--original-service", type=Path, required=True)
    producer.add_argument("--original-service-sha256", required=True)
    producer.add_argument("--component-manifest", type=Path, required=True)
    producer.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.operation == "invoke":
        result = native_call(args.request)
        print(json.dumps({"schema": result["schema"], "result_u64": result["result_u64"]}))
    else:
        result = build(args.compiler, args.compiler_sha256, args.original_service, args.original_service_sha256,
                       args.component_manifest, args.output)
        print(json.dumps({"passed": result["passed"], "product": result["candidate_service"], "unchanged_roles": 23}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
