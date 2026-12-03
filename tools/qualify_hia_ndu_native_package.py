"""Run actual native refusals for the complete NDU package and ZIP-mode owners."""
from pathlib import Path
from hashlib import sha256
import argparse
import ctypes
import json
import os
import struct
import sys
import time
import zipfile



def _component_source_snapshot(root):
    """Hash the same complete physical domain recorded by the wheel producer."""
    import stat
    result = {}
    for path in sorted(Path(root).rglob("*")):
        if "__pycache__" in path.parts or path.name.endswith(".pyc"):
            continue
        if path.is_file() or path.is_symlink():
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("component source is not a physical regular file")
            raw = path.read_bytes()
            result[str(path.relative_to(root))] = {
                "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                "mode": stat.S_IMODE(info.st_mode)}
    return result


def _check_component_source_snapshot(source, expected):
    if type(expected) is not dict or not expected:
        raise ValueError("complete component source snapshot is missing")
    for name, row in expected.items():
        if (type(name) is not str or type(row) is not dict
                or set(row) != {"bytes", "sha256", "mode"}
                or type(row["bytes"]) is not int or row["bytes"] < 0
                or type(row["mode"]) is not int
                or type(row["sha256"]) is not str
                or len(row["sha256"]) != 64
                or any(c not in "0123456789abcdef" for c in row["sha256"])):
            raise ValueError("component source snapshot extent or digest is malformed")
    if _component_source_snapshot(source) != expected:
        raise ValueError("complete physical component source changed")


def _admit_component_source(source, component, previous, take):
    """Admit the named current wheel report; retain the original older path."""
    if previous.get("schema") != "hepta.hia.ndu-native-component-wheel.v1":
        if previous.get("status") != "PASS" or previous.get("source_unchanged") is not True:
            raise ValueError("actual native construction did not complete")
        return None
    required = {
        "status": "PASS", "scope": "DEVELOPMENT_ONLY_COMPONENT_WHEEL",
        "physical_inputs_unchanged": True, "matching_current_cold": False,
        "whole_native_delivery_qualified": False, "retained_runner_unchanged": True,
        "installed_bytes_modes_restored": True, "source_tree_fallback_used": False,
        "original_installed_methods": 17, "default_entries": 3,
        "rank_mutation_controls": 97}
    if any(type(previous.get(key)) is not type(value) or previous[key] != value
           for key, value in required.items()):
        raise ValueError("named native wheel component report is incomplete")
    before_raw = take(Path(component) / "source-before.json")
    after_raw = take(Path(component) / "source-after.json")
    if type(before_raw) is not bytes or type(after_raw) is not bytes or before_raw != after_raw:
        raise ValueError("complete before/after component source snapshots differ")
    expected = json.loads(before_raw)
    _check_component_source_snapshot(source, expected)
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--component", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    if any(name == "hepta" or name.startswith("hepta.") for name in sys.modules):
        raise ValueError("native NDU controls require a fresh selected source process")
    sys.path.insert(0, str(source))
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools.hia_ndu_package import CONTRACTS, MEMBERS, POLICY, WORK_BYTES, package_input
    from tools.build_hia_source_build import _check_compile_receipt
    from tools.qualify_hia_selfhost import compile_stage
    from tools import hia_ndu_package as package_module

    captured = {}
    def take(path):
        path = Path(path)
        raw = path.read_bytes()
        if path in captured and captured[path] != raw:
            raise ValueError("native NDU control input changed: " + str(path))
        captured[path] = raw
        return raw
    take(Path(__file__))
    take(Path(package_module.__file__))
    if Path(package_module.__file__).resolve() != source / "tools/hia_ndu_package.py":
        raise ValueError("NDU controls imported a foreign package builder")
    component = args.component.resolve(strict=True)
    previous = json.loads(take(component / "result.json"))
    source_snapshot = _admit_component_source(source, component, previous, take)
    previous_policy = json.loads(take(component / "native-package-report.json"))
    compiler = take(args.compiler)
    policy = take(source / POLICY)
    if sha256(policy).hexdigest() != previous_policy["policy_source"]["sha256"]:
        raise ValueError("controls are not using the actual construction inputs")
    previous_image_path = component / "construction/package-policy/ndu-package-members.image.bin"
    if Path(previous_policy["compile_receipt"]["produced_image"]) != previous_image_path:
        raise ValueError("actual policy receipt points outside its construction")
    _check_compile_receipt(previous_policy["compile_receipt"], compiler=compiler,
                           source=policy, produced=take(previous_image_path))
    compile_dir = output / "independent-policy-build"
    compile_dir.mkdir(mode=0o700)
    image_path, receipt = compile_stage(compile_dir, "ndu-package-members", args.compiler, policy)
    image_raw = take(image_path)
    _check_compile_receipt(receipt, compiler=compiler, source=policy, produced=image_raw)
    if sha256(image_raw).hexdigest() != previous_policy["compile_receipt"]["produced_sha256"]:
        raise ValueError("independent policy compilation changed the complete native image")
    image = NativeHiaJsonImage(image_raw, sha256(image_raw).hexdigest())
    products = {public: take(component / "construction/products" / public)
                for _, public, _, _ in MEMBERS}
    files = {}
    for name, pin in CONTRACTS:
        raw = take(source / name)
        if sha256(raw).hexdigest() != pin:
            raise ValueError("original NDU contract changed")
        files["hepta/_data/" + name] = raw
        for relative, digest in json.loads(raw)["source_files"].items():
            raw_source = take(source / relative)
            if sha256(raw_source).hexdigest() != digest:
                raise ValueError("original NDU source changed")
            files["hepta/_data/" + relative] = raw_source
    wire = package_input(products, files)
    (output / "complete-input.bin").write_bytes(wire)
    expected = bytearray(struct.pack("<8s2Q", b"HIANDUP1", 8, previous_policy["output_bytes"]))
    for _, public, resource, mode in MEMBERS:
        name = ("hepta/" + resource).encode()
        raw = products[public]
        expected += struct.pack("<3Q", len(name), mode, len(raw)) + sha256(raw).digest() + name + raw
    expected = bytes(expected)
    if sha256(expected).hexdigest() != previous_policy["output_sha256"]:
        raise ValueError("independent complete member stream differs from the actual output")
    records = []
    started = time.monotonic()

    def call(label, packet, capacity, *, work_capacity=WORK_BYTES, correct=None,
             expected_code=None, reconstruction=None):
        original = bytes(packet)
        input_buffer = ctypes.create_string_buffer(original, len(original))
        result = ctypes.create_string_buffer(capacity + 32)
        work = ctypes.create_string_buffer(work_capacity + 32)
        ctypes.memset(result, 165, len(result))
        ctypes.memset(work, 165, len(work))
        begin = time.monotonic()
        used = image._entry(input_buffer, len(original), result, capacity, work, work_capacity)
        elapsed = time.monotonic() - begin
        if input_buffer.raw != original or result.raw[capacity:] != b"\xa5" * 32 or work.raw[work_capacity:] != b"\xa5" * 32:
            raise ValueError("native NDU owner changed an input or extent canary: " + label)
        if correct is None:
            if used != expected_code or result.raw != b"\xa5" * len(result):
                raise ValueError("native NDU owner accepted or partially published a refused frame: " + label)
        elif used != len(correct) or result.raw[:used] != correct:
            raise ValueError("native NDU owner changed the complete expected output: " + label)
        records.append({"case": label, "input_bytes": len(original),
                        "input_sha256": sha256(original).hexdigest(), "capacity": capacity,
                        "work_capacity": work_capacity, "return": used, "seconds": elapsed,
                        "accepted": correct is not None, "output_sha256": None if correct is None else sha256(correct).hexdigest(),
                        "input_and_canaries_unchanged": True, "reconstruction": reconstruction})
        (output / "controls.json").write_text(json.dumps(records, indent=2) + "\n")

    call("all-99-inputs-and-all-eight-members", wire, len(expected), correct=expected,
         reconstruction={"base": "complete-input.bin", "patches": []})
    def patched(label, offset, value, code=16):
        raw = bytearray(wire)
        prior = bytes(raw[offset:offset + len(value)])
        raw[offset:offset + len(value)] = value
        call(label, raw, len(expected), expected_code=code,
             reconstruction={"base": "complete-input.bin",
                             "patches": [{"offset": offset, "before_hex": prior.hex(), "after_hex": value.hex()}]})
    patched("unknown-operation", 0, b"BADNDU01")
    patched("wrong-version", 8, struct.pack("<Q", 2))
    patched("wrong-count", 16, struct.pack("<Q", 98))
    patched("wrong-whole-extent", 24, struct.pack("<Q", len(wire) - 1))
    call("short-output", wire, len(expected) - 1, expected_code=16,
         reconstruction={"base": "complete-input.bin", "patches": []})
    call("short-workspace", wire, len(expected), work_capacity=WORK_BYTES - 1, expected_code=16,
         reconstruction={"base": "complete-input.bin", "patches": []})
    call("trailing-input", wire + b"x", len(expected), expected_code=16,
         reconstruction={"base": "complete-input.bin", "append_hex": "78"})
    at = 32
    for ordinal in range(99):
        actual, name_size, size = struct.unpack_from("<3Q", wire, at)
        assert actual == ordinal and size > 0
        name = wire[at + 24:at + 24 + name_size].decode()
        begin = at + 24 + name_size
        patched("whole-payload-digest:" + name, begin + size - 1,
                bytes([wire[begin + size - 1] ^ 1]), code=17)
        at = begin + size
    assert at == len(wire)
    patched("wrong-first-name", 56, bytes([wire[56] ^ 1]))
    patched("wrong-first-ordinal", 32, struct.pack("<Q", 1))
    wheel = Path(previous["wheel"]["path"])
    wheel_raw = take(wheel)
    if sha256(wheel_raw).hexdigest() != previous["wheel"]["sha256"]:
        raise ValueError("actual complete wheel changed")
    central_records = {}
    with zipfile.ZipFile(wheel) as archive:
        if archive.testzip() is not None:
            raise ValueError("actual wheel CRC check failed")
        at = archive.start_dir
        for info in archive.infolist():
            name_size, extra, comment = struct.unpack_from("<3H", wheel_raw, at + 28)
            end = at + 46 + name_size + extra + comment
            central_records[info.filename] = wheel_raw[at:end]
            at = end
    for index, (_, _, resource, _) in enumerate(MEMBERS):
        name = "hepta/" + resource
        correct = central_records[name]
        base = bytearray(correct)
        struct.pack_into("<I", base, 38, 0o100644 << 16)
        packet = struct.pack("<8s3Q", b"HIANDUZ1", index, len(base), 0) + base
        path = output / ("zip-input-" + str(index) + ".bin")
        path.write_bytes(packet)
        reconstruction = {"base": path.name, "patches": []}
        call("zip-mode:" + name, packet, len(base), correct=correct, reconstruction=reconstruction)
        for label, offset, value in (
                ("wrong-role", 8, struct.pack("<Q", 8)),
                ("unknown-name", 78, bytes([packet[78] ^ 1])),
                ("wrong-original-mode", 70, struct.pack("<I", 0o100755 << 16)),
                ("extra-field", 62, struct.pack("<H", 1)),
                ("comment", 64, struct.pack("<H", 1)),
                ("disk", 66, struct.pack("<H", 1))):
            changed = bytearray(packet)
            prior = bytes(changed[offset:offset + len(value)])
            changed[offset:offset + len(value)] = value
            call(label + ":" + name, changed, len(base), expected_code=16,
                 reconstruction={"base": path.name, "patches": [{"offset": offset,
                                 "before_hex": prior.hex(), "after_hex": value.hex()}]})
        call("short-zip-output:" + name, packet, len(base) - 1, expected_code=16,
             reconstruction=reconstruction)
    if source_snapshot is not None:
        _check_component_source_snapshot(source, source_snapshot)
    if any(path.read_bytes() != raw for path, raw in captured.items()):
        raise ValueError("native NDU qualification input changed before the terminal readback")
    pins = {str(path): {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            for path, raw in captured.items()}
    report = {"schema": "hepta.hia.ndu-native-package-controls.v1", "passed": True,
              "scope": "DEVELOPMENT_ONLY", "matching_current_cold": False,
              "whole_native_delivery_qualified": False, "controls": len(records),
              "accepted": sum(row["accepted"] for row in records),
              "refused": sum(not row["accepted"] for row in records),
              "original_99_payloads_individually_checked": True,
              "component_report_schema": previous.get("schema"),
              "complete_physical_source_snapshots_rechecked": source_snapshot is not None,
              "complete_case_inputs_recoverable": True, "physical_inputs_unchanged": True,
              "input_pins": pins, "independent_compile_receipt": receipt,
              "seconds": time.monotonic() - started}
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items()
                     if key not in ("input_pins", "independent_compile_receipt")}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
