"""Closed, source-bound observation of a native compiler's function records.

This is build diagnostics, never compiler admission or Store qualification.
The transport retains the actual complete bounded workspace. Publication
independently checks the fixed layout and source-order function descriptions.
No caller supplies a workspace address, offset, stride, capacity or symbol.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "hepta.hia.compiler-function-observation.v1"
CAPTURE_SCHEMA = "hepta.hia.compiler-workspace-capture.v1"
CAPACITY = 1 << 20
SOURCE = "examples/hia_bootstrap/selfhost.hepta"
GENERATOR = "tools/generate_hia_selfhost.py"


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def closed_layout():
    return {"schema": SCHEMA, "workspace_bytes": CAPACITY, "word_bytes": 8,
            "function_base": 4096, "function_stride": 320, "maximum_functions": 160,
            "function_count_offset": 1024, "current_function_count_offset": 64,
            "output_end_offset": 56, "error_offset": 40, "output_mode_offset": 232,
            "exports_offset": 640,
            "record_fields": {"start": 0, "blocks": 16, "parameters": 24, "results": 184},
            "source_symbols": {"entry": "f0", "function_parser": "f1",
                               "function_record_writer": "f14", "word_reader": "f37",
                               "word_writer": "f36"}}


def validate_selection(selected, image_format, capacity, workspace_size):
    if type(selected) is not bool:
        raise ValueError("compiler observation is a closed boolean selection")
    if selected and (image_format != "flat-x86-64" or type(capacity) is not int
                     or capacity != CAPACITY or type(workspace_size) is not int
                     or workspace_size != CAPACITY):
        raise ValueError("compiler observation requires the unchanged full flat byte ABI")


def _read(path, maximum):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > maximum:
            raise ValueError("compiler observation is not bounded ordinary evidence")
        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read(maximum + 1)
        identity = lambda row: (row.st_dev, row.st_ino, row.st_mode, row.st_size,
                                row.st_mtime_ns, row.st_ctime_ns)
        if (len(raw) != before.st_size or identity(os.fstat(fd)) != identity(before)
                or identity(path.lstat()) != identity(before)):
            raise ValueError("compiler observation changed while reading")
        return raw
    finally:
        os.close(fd)


@dataclass(frozen=True)
class FunctionObservation:
    request_bytes: bytes
    sources_bytes: bytes
    functions: tuple
    image_sha256: str
    input_sha256: str

    @property
    def request(self):
        # Return a new value; a caller cannot mutate the captured authority.
        return json.loads(self.request_bytes)


def validate_capture(observation, image_bytes, source, image_format, capacity, workspace_size):
    """Reject substituted layouts before entering either native transport."""
    if type(observation) is not FunctionObservation:
        raise ValueError("compiler observation requires a captured fixed layout")
    validate_selection(True, image_format, capacity, workspace_size)
    definition, sources = observation.request, json.loads(observation.sources_bytes)
    if (type(definition) is not dict or set(definition) != {
            "schema", "layout", "source_manifest_sha256", "compiler_source_sha256",
            "generator_source_sha256", "compiler_symbols"}
            or definition["schema"] != SCHEMA or encoded(definition["layout"]) != encoded(closed_layout())
            or definition["source_manifest_sha256"] != digest(observation.sources_bytes)
            or definition["compiler_symbols"] != {"entry": "f0", "mutation_wrapper": "f13", "call_graph_checker": "f12"}
            or definition["compiler_source_sha256"] != sources.get(SOURCE)
            or definition["generator_source_sha256"] != sources.get(GENERATOR)
            or digest((ROOT / SOURCE).read_bytes()) != sources.get(SOURCE)
            or digest((ROOT / GENERATOR).read_bytes()) != sources.get(GENERATOR)
            or digest(image_bytes) != observation.image_sha256 or digest(source) != observation.input_sha256):
        raise ValueError("compiler observation layout or captured source identity differs")


def capture(image_bytes, source):
    """Capture current source/layout identity before executing any image."""
    from tools.hia_selfhost_contract import validated_snapshot
    from tools.generate_hia_selfhost import FBASE, FSTRIDE, function_names
    from tools.hia_selfhost_limits import MAX_FUNCTIONS
    from hepta.hia_agent_assembly import _parse_assembly_document

    if type(image_bytes) is not bytes or type(source) is not bytes or not 0 < len(source) <= CAPACITY:
        raise ValueError("compiler observation requires bounded captured bytes")
    contract, sources = validated_snapshot()
    layout = closed_layout()
    names = function_names()
    actual_symbols = {"entry": names["compile"], "function_parser": names["parse_function"],
                      "function_record_writer": names["function_start"],
                      "word_reader": names["get"], "word_writer": names["put"]}
    if (contract.get("compiler_function_observation") != layout
            or (FBASE, FSTRIDE, MAX_FUNCTIONS) != (4096, 320, 160)
            or actual_symbols != layout["source_symbols"]
            or contract["compiler_symbols"]["entry"] != actual_symbols["entry"]
            or contract["compiler_symbols"]["mutation_wrapper"] != names["wrapper"]
            or contract["compiler_symbols"]["call_graph_checker"] != names["check_calls"]):
        raise ValueError("compiler observation layout or source symbols differ")
    compiler_source = (ROOT / SOURCE).read_bytes()
    if digest(compiler_source) != sources[SOURCE]:
        raise ValueError("compiler observation source changed")
    for symbol in actual_symbols.values():
        if compiler_source.count(("\nfn " + symbol + "(").encode()) != 1:
            raise ValueError("compiler observation source symbol is absent or ambiguous")
    document = _parse_assembly_document(source)
    if document.get("schema") not in {"hepta.hia.program.v8", "hepta.hia.program.v9"} or document.get("exports"):
        raise ValueError("function observation requires an ordinary borrowed flat source")
    functions = document["functions"]
    if not 0 < len(functions) <= MAX_FUNCTIONS:
        raise ValueError("compiler observation function inventory exceeds the fixed limit")
    primitive = {"bool", "u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64", "usize", "readbuf", "mutbuf"}
    rows = []
    for function in functions:
        types = [value["type"] for value in function["params"]] + function["returns"]
        if (not set(function["effects"]) <= {"read", "write", "trap"}
                or any(type(kind) is not str or kind not in primitive for kind in types)):
            raise ValueError("function observation excludes owned resources and external effects")
        rows.append((function["name"], len(function["params"]), len(function["blocks"]), len(function["returns"])))
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError("compiler observation requires unique source functions")
    request = {"schema": SCHEMA, "layout": layout,
               "source_manifest_sha256": digest(encoded(sources)),
               "compiler_source_sha256": sources[SOURCE],
               "generator_source_sha256": sources[GENERATOR],
               "compiler_symbols": contract["compiler_symbols"]}
    return FunctionObservation(encoded(request), encoded(sources), tuple(rows),
                               digest(image_bytes), digest(source))


def verify(directory, label, observation, result, source, output):
    """Check actual transport evidence before compile_stage publishes an image."""
    from tools.qualify_hia_selfhost import source_manifest

    if type(observation) is not FunctionObservation:
        raise ValueError("compiler observation lacks its captured source/layout")
    directory = Path(directory)
    request_raw = _read(directory / (label + ".request.json"), CAPACITY)
    request = json.loads(request_raw)
    definition = observation.request
    bound_sources = json.loads(observation.sources_bytes)
    captured = result.get("compiler_workspace_capture")
    workspace_path = directory / (label + ".compiler-workspace.bin")
    expected_keys = {"schema", "path", "bytes", "sha256", "request_sha256"}
    if (definition.get("schema") != SCHEMA or encoded(definition.get("layout")) != encoded(closed_layout())
            or definition.get("source_manifest_sha256") != digest(observation.sources_bytes)
            or definition.get("compiler_source_sha256") != bound_sources.get(SOURCE)
            or definition.get("generator_source_sha256") != bound_sources.get(GENERATOR)
            or request.get("compiler_function_observation") != definition
            or request.get("image_sha256") != observation.image_sha256
            or request.get("source_sha256") != observation.input_sha256
            or digest(source) != observation.input_sha256
            or type(captured) is not dict or set(captured) != expected_keys
            or captured["schema"] != CAPTURE_SCHEMA or captured["path"] != str(workspace_path.resolve())
            or type(captured["bytes"]) is not int or captured["bytes"] != CAPACITY
            or captured["request_sha256"] != digest(request_raw)
            or request.get("capacity") != CAPACITY or request.get("workspace_size") != CAPACITY
            or len(output) != CAPACITY):
        raise ValueError("compiler observation request or capture identity differs")
    workspace = _read(workspace_path, CAPACITY)
    if len(workspace) != CAPACITY or digest(workspace) != captured["sha256"]:
        raise ValueError("compiler workspace bytes differ from the actual transport receipt")
    if result.get("transport") == "HIA-emitted-static-ELF-observer-v2":
        raw = _read(directory / (label + ".compiler-response.bin"), 3 * CAPACITY + 24)
        boundary = 24 + len(source) + len(output)
        if (len(raw) != boundary + CAPACITY or raw[:8] != b"HIAOBR02"
                or struct.unpack_from("<2Q", raw, 8) != (result["result_u64"], result["native_elapsed_ns"])
                or raw[24:24 + len(source)] != source or raw[24 + len(source):boundary] != output
                or raw[boundary:] != workspace):
            raise ValueError("original native observer response differs from compiler workspace evidence")
    else:
        child = json.loads(_read(directory / (label + ".stdout.log"), CAPACITY))
        if (child.get("compiler_workspace_capture") != captured
                or child.get("image_sha256") != observation.image_sha256
                or child.get("source_sha256") != observation.input_sha256
                or child.get("output_sha256") != digest(output)
                or child.get("source_unchanged") is not True):
            raise ValueError("original disposable child receipt differs from compiler workspace evidence")
    if _read(directory / (label + ".output.bin"), CAPACITY) != output:
        raise ValueError("compiler output bytes changed before observation publication")
    word = lambda at: struct.unpack_from("<Q", workspace, at)[0]
    count = len(observation.functions)
    size = result["core_u32"]
    if (word(1024) != count or word(64) != count or word(56) != size
            or word(40) != 0 or word(232) != 0 or word(640) != 0):
        raise ValueError("native compiler counters differ from source function inventory or flat output")
    starts = [word(4096 + index * 320) for index in range(count)]
    ends = [*starts[1:], size]
    rows = []
    for index, ((name, parameters, blocks, returns), start, end) in enumerate(zip(observation.functions, starts, ends, strict=True)):
        base = 4096 + index * 320
        if (not 0 < start < end <= size or output[start:start + 4] != b"\x55\x48\x89\xe5"
                or (word(base + 24), word(base + 16), word(base + 184)) != (parameters, blocks, returns)):
            raise ValueError("native function record differs from its independent source description")
        rows.append({"ordinal": index, "name": name, "start": start, "end": end,
                     "bytes": end - start, "parameters": parameters, "blocks": blocks, "results": returns})
    if encoded(source_manifest()) != observation.sources_bytes:
        raise ValueError("compiler observation source closure changed before publication")
    return {**observation.request, "image_sha256": observation.image_sha256,
            "input_sha256": observation.input_sha256, "output_sha256": digest(output[:size]),
            "workspace_sha256": captured["sha256"], "request_sha256": digest(request_raw),
            "functions": rows, "fixed_layout_independently_checked": True,
            "compiler_admission_authority": False, "native_store_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "source", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    from tools.build_hia_json_preflight import admit_cold_build
    from tools.qualify_hia_selfhost import compile_stage
    compiler, cold, source = args.compiler.read_bytes(), args.cold_report.read_bytes(), args.source.read_bytes()
    sources = admit_cold_build(compiler, cold)
    args.output.mkdir(mode=0o700)
    path, receipt = compile_stage(args.output, "observed", args.compiler, source,
                                  compiler_function_observation=True)
    if (args.compiler.read_bytes() != compiler or args.cold_report.read_bytes() != cold
            or args.source.read_bytes() != source or admit_cold_build(compiler, cold) != sources):
        raise ValueError("source-bound compiler observation input changed")
    report = {"schema": SCHEMA, "compiler": str(args.compiler.resolve()),
              "cold_report_sha256": digest(cold), "produced_image": str(path),
              "observation": receipt["compiler_function_observation"], "qualification_authority": False}
    (args.output / "observation.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    if __package__ in {None, ""}:
        sys.path.insert(0, str(ROOT))
    main()
