"""Observe explicit HIA SDK/session candidates, without tool or job dispatch.

The supplied compiler is trusted executable input. A compiler digest does not
qualify changed sources, a complete installed service, or a release. Compilation
uses the ordinary bounded native compiler child; consumption is stdlib-only.
"""
from __future__ import annotations
import argparse
import ctypes
import gzip
from hashlib import sha256
import json
import mmap
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "sdk": "examples/hia_bootstrap/mcp_sdk_request.hepta",
    "stdio": "examples/hia_bootstrap/mcp_service_session.hepta",
    "http": "examples/hia_bootstrap/mcp_http_session_policy.hepta",
}
SDK_SOURCES = {
    "legacy14": "examples/hia_bootstrap/mcp_sdk_request.hepta",
    "job-control-v1": "examples/hia_bootstrap/mcp_jobs_v1_sdk_request.hepta",
}
LIMIT = 8 << 20
SESSION_STATE = 64 + 262144 * 72 + LIMIT
SESSION_WORKSPACE = SESSION_STATE + 256
SESSION_OUTPUT = (16 << 20) + 512
DISPATCH = 0xffffffeb
GUARD = b"\x9d" * 64
CATALOG = "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
PROFILES = "tests/fixtures/hia_mcp_sdk_wire_profiles.json"
BUILD_SCHEMA = "hepta.hia.mcp-whole-wire-component-build.v1"
LEGACY_TOOLS = (
    "hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect",
    "hia_candidate", "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt", "hia_rollback",
)


def catalog_roles(tools):
    """Bind native dispatch ordinals to either complete reviewed public order."""
    if type(tools) not in (list, tuple) or tuple(tools) not in (
            LEGACY_TOOLS, (*LEGACY_TOOLS, "hia_slot_status")):
        raise ValueError("this qualification requires the reviewed eleven or slot tool order")
    count = len(tools)
    return {"resource": count + 1, "history": count + 2,
            "job_status": count + 5, "job_cancel": count + 6}


def digest(raw):
    return sha256(raw).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def pin(value):
    if type(value) is not str or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError("expected an explicit lowercase SHA256")
    return value


def source_paths(sdk_profile):
    if sdk_profile not in SDK_SOURCES:
        raise ValueError("unknown explicit native SDK profile")
    return {**SOURCES, "sdk": SDK_SOURCES[sdk_profile]}


def capture_sources(sdk_profile):
    return {name: (ROOT / path).read_bytes() for name, path in source_paths(sdk_profile).items()}


def build(compiler, compiler_sha256, output, sdk_profile):
    if output.exists():
        raise ValueError("candidate output must be a new directory")
    original_compiler = compiler.read_bytes()
    if digest(original_compiler) != pin(compiler_sha256):
        raise ValueError("compiler bytes do not match the explicit pin")
    sys.path.insert(0, str(ROOT))
    from tools.generate_hia_mcp_sdk_request import render as sdk_render
    from tools.generate_hia_mcp_service_session import render as session_render
    from tools.generate_hia_mcp_http_session_policy import render as http_render
    from tools.qualify_hia_selfhost import compile_stage
    if sdk_profile == "job-control-v1":
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_mcp_service import document
        from tools.generate_hia_mcp_job_control_v1 import service_sdk
        sdk_render = lambda: render_assembly(document(service_sdk(), "mcp_jobs_v1_sdk_request"))
    sources = capture_sources(sdk_profile)
    for name, render in (("sdk", sdk_render), ("stdio", session_render), ("http", http_render)):
        if render().encode("utf-8") != sources[name]:
            raise ValueError("native source differs from its normal author: " + name)
    author_files = {str(Path(module.__file__).resolve().relative_to(ROOT)):
                    Path(module.__file__).read_bytes()
                    for name, module in tuple(sys.modules.items())
                    if (name == "hepta" or name.startswith(("hepta.", "tools.")))
                    and getattr(module, "__file__", None)
                    and Path(module.__file__).resolve().is_relative_to(ROOT)}
    author_files[Path(__file__).resolve().relative_to(ROOT).as_posix()] = Path(__file__).read_bytes()
    catalog = (ROOT / CATALOG).read_bytes()
    profiles = (ROOT / PROFILES).read_bytes()
    output.mkdir(mode=0o700, parents=True)
    manifest = {"schema": BUILD_SCHEMA, "sdk_profile": sdk_profile, "compiler_sha256": compiler_sha256,
                "compiler_bytes": len(original_compiler), "components": {},
                "catalog_sha256": digest(catalog),
                "frozen_profiles_sha256": digest(profiles),
                "author_sources": {p: digest(raw) for p, raw in sorted(author_files.items())},
                "component_qualification": False,
                "new_sources_in_prior_cold_qualification": False,
                "whole_mcp_server_qualified": False, "installed_service_changed": False}
    for name, source in sources.items():
        image, receipt = compile_stage(output, name, compiler, source)
        raw = image.read_bytes()
        manifest["components"][name] = {
            "source_path": source_paths(sdk_profile)[name], "source_bytes": len(source),
            "source_sha256": digest(source), "image_path": image.name,
            "image_bytes": len(raw), "image_sha256": digest(raw),
            "native_compile_receipt": receipt,
        }
    if (compiler.read_bytes() != original_compiler or capture_sources(sdk_profile) != sources
            or (ROOT / CATALOG).read_bytes() != catalog
            or (ROOT / PROFILES).read_bytes() != profiles
            or any((ROOT / path).read_bytes() != raw for path, raw in author_files.items())):
        raise ValueError("complete candidate input custody changed during compilation")
    write_json(output / "build.json", manifest)
    return manifest


class Image:
    """Copy exact candidate bytes, then remove write permission before entry."""
    def __init__(self, raw):
        self.raw = raw
        self.memory = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.memory.write(raw)
        self.address = ctypes.addressof(ctypes.c_ubyte.from_buffer(self.memory))
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
        libc.mprotect.restype = ctypes.c_int
        if libc.mprotect(self.address, len(raw), mmap.PROT_READ | mmap.PROT_EXEC) != 0:
            raise OSError(ctypes.get_errno(), "candidate RX mapping failed")
        self.entry = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t,
                                     ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
                                     ctypes.c_size_t)(self.address)
        self.verify()

    def verify(self):
        if ctypes.string_at(self.address, len(self.raw)) != self.raw:
            raise AssertionError("actual loaded image bytes changed")
        regions = []
        for line in Path("/proc/self/maps").read_text().splitlines():
            address, permissions, *_ = line.split()
            begin, end = (int(part, 16) for part in address.split("-"))
            if begin <= self.address < end:
                regions.append((begin, end, permissions))
        if (len(regions) != 1 or regions[0][1] < self.address + len(self.raw)
                or regions[0][2][:3] != "r-x"):
            raise AssertionError("entire loaded image is not one RX interval")

    def close(self):
        self.verify()
        del self.entry
        self.memory.close()


class Session:
    def __init__(self, sdk, policy, directory):
        self.sdk, self.policy, self.directory = sdk, policy, directory
        self.sdk_work = ctypes.create_string_buffer(32768 + len(GUARD))
        self.sdk_output = ctypes.create_string_buffer(160 + len(GUARD))
        self.workspace = ctypes.create_string_buffer(SESSION_WORKSPACE + len(GUARD))
        self.output = ctypes.create_string_buffer(SESSION_OUTPUT + len(GUARD))
        for memory, size in self.buffers():
            ctypes.memmove(ctypes.addressof(memory) + size, GUARD, len(GUARD))
        self.records = []

    def buffers(self):
        return ((self.sdk_work, 32768), (self.sdk_output, 160),
                (self.workspace, SESSION_WORKSPACE), (self.output, SESSION_OUTPUT))

    def call(self, name, raw, *, dispatch=None, error=None, result=False,
             notification=False, expected_arguments=None, expected_id=None):
        if type(raw) is dict:
            raw = json.dumps(raw, separators=(",", ":"), ensure_ascii=True).encode()
        original = bytes(raw)
        source = ctypes.create_string_buffer(original)
        self.sdk.verify()
        self.policy.verify()
        status = self.sdk.entry(source, len(original), self.sdk_output, 160, self.sdk_work, 32768)
        if status not in (1, 160):
            raise AssertionError((name, "SDK did not produce a session input", status))
        struct.pack_into("<Q", self.workspace, SESSION_STATE + 8, status)
        if status == 160:
            ctypes.memmove(ctypes.addressof(self.workspace) + SESSION_STATE + 16,
                           self.sdk_output, 160)
        returned = self.policy.entry(source, len(original), self.output, SESSION_OUTPUT,
                                     self.workspace, SESSION_WORKSPACE)
        if returned > 0xffffffff:
            raise AssertionError((name, "nonzero high RAX", returned))
        if source.raw[:len(original)] != original:
            raise AssertionError((name, "input bytes changed"))
        for memory, size in self.buffers():
            if ctypes.string_at(ctypes.addressof(memory) + size, len(GUARD)) != GUARD:
                raise AssertionError((name, "buffer tail changed"))
        answer = None
        descriptor = None
        if dispatch is not None:
            if returned != DISPATCH:
                raise AssertionError((name, "expected dispatch", returned, self.output.raw[:256]))
            magic, *words = struct.unpack("<8s11Q", self.output.raw[:96])
            if magic != b"HIAMSQ01" or (words[0], words[3]) != dispatch:
                raise AssertionError((name, "wrong dispatch descriptor", magic, words))
            for at, width in ((words[1], words[2]), (words[4], words[5]), (words[7], words[8])):
                if at + width > len(original):
                    raise AssertionError((name, "descriptor span exceeds original wire"))
            if expected_arguments is not None and original[words[4]:words[4] + words[5]] != expected_arguments:
                raise AssertionError((name, "original argument bytes changed"))
            if expected_id is not None and original[words[1]:words[1] + words[2]] != expected_id:
                raise AssertionError((name, "original ID bytes changed"))
            descriptor = words
        elif notification:
            if returned != 0:
                raise AssertionError((name, "notification outcome", returned))
        else:
            if not 0 < returned <= SESSION_OUTPUT:
                raise AssertionError((name, "unexpected policy status", returned))
            response = self.output.raw[:returned]
            answer = json.loads(response)
            if (answer.get("jsonrpc") != "2.0" or not response.endswith(b"\n")
                    or response.count(b"\n") != 1):
                raise AssertionError((name, "invalid exact response", response))
            if error is not None:
                expected = {"jsonrpc": "2.0", "id": json.loads(expected_id or b'"case"'),
                            "error": {"code": -32602, "message": error}}
                if answer != expected:
                    raise AssertionError((name, answer, expected))
            elif result and answer != {"jsonrpc": "2.0", "id": json.loads(expected_id or b'"case"'), "result": {}}:
                raise AssertionError((name, "not the exact successful ping", answer))
            elif not result and ("result" not in answer or "error" in answer):
                raise AssertionError((name, "not a successful initialization", answer))
        self.sdk.verify()
        self.policy.verify()
        number = len(self.records)
        (self.directory / f"{number:03d}.input.gz").write_bytes(gzip.compress(original, mtime=0))
        record = {"name": name, "input_bytes": len(original), "input_sha256": digest(original),
                  "sdk_status": status, "session_return_u64": returned,
                  "response": answer, "dispatch_descriptor": descriptor,
                  "input_and_tail_guards_unchanged": True, "whole_loaded_rx_before_after": True}
        self.records.append(record)
        write_json(self.directory / "partial.json", self.records)
        return record


def request(method, params=None, identifier="case"):
    result = {"jsonrpc": "2.0", "id": identifier, "method": method}
    if params is not None:
        result["params"] = params
    return result


def raw_request(method, params, *, extra=b""):
    return (b'{"jsonrpc":"2.0","id":"case","method":'
            + json.dumps(method).encode() + b',"params":' + params + extra + b'}')


def exercise(session, tools, *, http, initialization, job_controls):
    roles = catalog_roles(tools)
    first = session.call("initialize", request("initialize", {
        "protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "whole-wire-component-consumer", "version": "1"}}, "init"))
    if first["response"] != {"jsonrpc": "2.0", "id": "init", "result": initialization}:
        raise AssertionError("actual initialization differs from the frozen positive profile")
    session.call("initialized", {"jsonrpc": "2.0", "method": "notifications/initialized"}, notification=True)
    arguments = rb'{ "section" : "manifest", "opaque": [null,true,{"text":"\u4e2d"}] }'
    for ordinal, tool in enumerate(tools, 1):
        params = b'{"name":' + json.dumps(tool).encode() + b',"arguments":' + arguments + b'}'
        session.call("catalog-tool-" + tool, raw_request("tools/call", params),
                     dispatch=(2, ordinal), expected_arguments=arguments, expected_id=b'"case"')
    for label, suffix in (("missing", b""), ("null", b',"arguments":null')):
        session.call(label + "-arguments", raw_request("tools/call", b'{"name":"hia_describe"' + suffix + b'}'),
                     dispatch=(2, 1), expected_arguments=b"")
    empty = raw_request("tools/call", b'{"name":"hia_describe","arguments":{}}')
    session.call("valid-wire-before-schema", empty, dispatch=(2, 1), expected_arguments=b"{}")
    refusal = "HIA native wire admission refused"
    for label, params, extra in (
        ("same-argument-key", b'{"name":"hia_describe","arguments":{"section":"manifest","section":"manifest"}}', b""),
        ("changed-argument-key", b'{"name":"hia_describe","arguments":{"section":"manifest","section":"tools"}}', b""),
        ("escaped-argument-key", rb'{"name":"hia_describe","arguments":{"section":"manifest","sect\u0069on":"manifest"}}', b""),
        ("nested-argument-key", b'{"name":"hia_describe","arguments":{"opaque":{"x":1,"x":1}}}', b""),
        ("ignored-top-level-key", b'{"name":"hia_describe","arguments":{}}', b',"extra":1,"extra":1'),
        ("ignored-params-key", b'{"name":"hia_describe","arguments":{},"extra":1,"extra":1}', b""),
    ):
        session.call(label, raw_request("tools/call", params, extra=extra), error=refusal)
    session.call("exact-hia-wire-limit", b" " * (LIMIT - len(empty)) + empty, dispatch=(2, 1), expected_arguments=b"{}")
    session.call("over-hia-wire-limit-before-schema", b" " * (LIMIT + 1 - len(empty)) + empty, error=refusal)
    if http:
        session.call("http-bom-hia-wire-refused", b"\xef\xbb\xbf" + empty, error=refusal)
    else:
        session.call("stdio-one-bom-hia-wire", b"\xef\xbb\xbf" + empty, dispatch=(2, 1), expected_arguments=b"{}")
    for identifier in (-9223372036854775808, -1, 0, 9223372036854775807, "\u0000\u4e2d"):
        raw = json.dumps(request("tools/call", {"name": "hia_describe", "arguments": {}}, identifier),
                         separators=(",", ":"), ensure_ascii=True).encode()
        session.call("id-" + str(identifier), raw, dispatch=(2, 1), expected_arguments=b"{}",
                     expected_id=json.dumps(identifier, separators=(",", ":"), ensure_ascii=True).encode())
    uri = rb'"hia:\/\/artifact\/kept\u002dbytes"'
    resource = raw_request("resources/read", b'{"uri":' + uri + b'}')
    session.call("hia-resource", resource, dispatch=(5, roles["resource"]), expected_arguments=uri)
    session.call("hia-resource-ignored-duplicate", raw_request("resources/read", b'{"uri":' + uri + b'}',
                 extra=b',"extra":0,"extra":0'), error="HIA resource wire admission refused")
    session.call("hia-resource-exact-wire-limit", b" " * (LIMIT - len(resource)) + resource,
                  dispatch=(5, roles["resource"]), expected_arguments=uri)
    session.call("hia-resource-over-wire-limit", b" " * (LIMIT + 1 - len(resource)) + resource,
                 error="HIA resource wire admission refused")
    if http:
        session.call("http-bom-resource-refused", b"\xef\xbb\xbf" + resource,
                     error="HIA resource wire admission refused")
    else:
        session.call("stdio-one-bom-resource", b"\xef\xbb\xbf" + resource,
                      dispatch=(5, roles["resource"]), expected_arguments=uri)
    # These SDK controls have their own policy, outside HIA wire admission.
    history = raw_request("tools/call", b'{"name":"request_history","arguments":{"x":1,"x":1}}',
                          extra=b',"extra":1,"extra":1')
    session.call("separate-history-policy", history, dispatch=(2, roles["history"]),
                 expected_arguments=b'{"x":1,"x":1}')
    if job_controls:
        for ordinal, name in ((roles["job_status"], "hia_job_status_v1"), (roles["job_cancel"], "hia_job_cancel_v1")):
            arguments = b'{ "job_id" : "component-only-no-execution" }'
            session.call("separate-job-control-" + name,
                         raw_request("tools/call", b'{"name":' + json.dumps(name).encode()
                                     + b',"arguments":' + arguments + b'}'),
                         dispatch=(2, ordinal), expected_arguments=arguments)
    ping = json.dumps(request("ping"), separators=(",", ":")).encode()
    session.call("sdk-ping-above-hia-limit", b" " * (LIMIT + 1 - len(ping)) + ping, result=True)
    session.call("recovery-ping", request("ping"), result=True)


def consume(manifest_path, output):
    before = manifest_path.read_bytes()
    manifest = json.loads(before)
    if manifest.get("schema") != BUILD_SCHEMA or set(manifest["components"]) != set(SOURCES):
        raise ValueError("unknown component manifest")
    sdk_profile = manifest.get("sdk_profile")
    paths = source_paths(sdk_profile)
    if output.exists():
        raise ValueError("consumer output must be a new directory")
    output.mkdir(mode=0o700)
    sources = capture_sources(sdk_profile)
    catalog = (ROOT / CATALOG).read_bytes()
    profiles_raw = (ROOT / PROFILES).read_bytes()
    if digest(catalog) != manifest["catalog_sha256"]:
        raise ValueError("catalog changed since native candidate build")
    if digest(profiles_raw) != manifest["frozen_profiles_sha256"]:
        raise ValueError("frozen positive SDK profiles changed")
    profiles = json.loads(profiles_raw)
    for path, expected in manifest["author_sources"].items():
        if Path(path).is_absolute() or ".." in Path(path).parts or digest((ROOT / path).read_bytes()) != pin(expected):
            raise ValueError("captured author or consumer source changed")
    tools = [item["name"] for item in json.loads(catalog)["tools"]]
    catalog_roles(tools)
    captures, images = {}, {}
    for name, row in manifest["components"].items():
        if (row["source_path"] != paths[name] or digest(sources[name]) != row["source_sha256"]
                or len(sources[name]) != row["source_bytes"] or Path(row["image_path"]).name != row["image_path"]):
            raise ValueError("component source or relative image identity differs")
        captures[name] = (manifest_path.parent / row["image_path"]).read_bytes()
        if digest(captures[name]) != row["image_sha256"] or len(captures[name]) != row["image_bytes"]:
            raise ValueError("complete component image differs")
        receipt = row["native_compile_receipt"]
        if (receipt.get("status") != "returned" or receipt.get("abi_status") != 0
                or receipt.get("format") != "flat-x86-64"
                or receipt.get("return_encoding") != "zero-extended-u32"
                or receipt.get("produced_bytes") != len(captures[name])
                or receipt.get("result_u64") != len(captures[name])
                or receipt.get("core_u32") != len(captures[name])
                or receipt.get("produced_sha256") != row["image_sha256"]
                or receipt.get("source_sha256") != row["source_sha256"]
                or receipt.get("input_sha256") != row["source_sha256"]
                or receipt.get("artifact_sha256") != manifest["compiler_sha256"]
                or receipt.get("image_sha256") != manifest["compiler_sha256"]
                or receipt.get("source_unchanged") is not True
                or receipt.get("forbidden_compiler_modules_loaded") != []):
            raise ValueError("actual bounded native compiler receipt differs")
        images[name] = Image(captures[name])
    started = time.monotonic_ns()
    cases = {}
    try:
        for label in ("stdio", "http"):
            directory = output / label
            directory.mkdir(mode=0o700)
            session = Session(images["sdk"], images[label], directory)
            profile = "reference_initialization_profile" if label == "http" else "native_initialization_profile"
            exercise(session, tools, http=(label == "http"), initialization=profiles[profile],
                     job_controls=(sdk_profile == "job-control-v1"))
            cases[label] = session.records
        if (capture_sources(sdk_profile) != sources or manifest_path.read_bytes() != before
                or (ROOT / CATALOG).read_bytes() != catalog
                or (ROOT / PROFILES).read_bytes() != profiles_raw
                or any((manifest_path.parent / manifest["components"][name]["image_path"]).read_bytes() != raw
                       for name, raw in captures.items())):
            raise AssertionError("complete consumer source/image custody changed")
        forbidden = sorted(name for name in sys.modules if name == "hepta" or name.startswith(("hepta.", "tools.")))
        if forbidden:
            raise AssertionError(("consumer loaded a source translator", forbidden))
        report = {"schema": "hepta.hia.mcp-whole-wire-component-qualification.v1", "passed": True,
                  "manifest_sha256": digest(before), "sdk_profile": sdk_profile, "cases": cases,
                  "count": sum(len(rows) for rows in cases.values()),
                  "elapsed_ns": time.monotonic_ns() - started,
                  "actual_sdk_and_session_images": True, "loaded_images_full_rx_before_after": True,
                  "forbidden_compiler_modules_loaded": forbidden,
                  "new_sources_in_prior_cold_qualification": False,
                  "whole_mcp_server_qualified": False, "whole_http_server_qualified": False,
                  "installed_service_changed": False,
                  "business_audit_or_bridge_executed": False,
                  "historical_1146_gate_replayed": False}
        write_json(output / "qualification.json", report)
        return report
    finally:
        for image in images.values():
            image.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--compiler", type=Path, required=True)
    builder.add_argument("--compiler-sha256", required=True)
    builder.add_argument("--sdk-profile", choices=tuple(SDK_SOURCES), required=True)
    builder.add_argument("--output", type=Path, required=True)
    consumer = sub.add_parser("consume")
    consumer.add_argument("--manifest", type=Path, required=True)
    consumer.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.operation == "build":
        report = build(args.compiler, args.compiler_sha256, args.output, args.sdk_profile)
        print(json.dumps({"schema": report["schema"], "components": sorted(report["components"])}))
    else:
        report = consume(args.manifest, args.output)
        print(json.dumps({"schema": report["schema"], "passed": report["passed"], "count": report["count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
