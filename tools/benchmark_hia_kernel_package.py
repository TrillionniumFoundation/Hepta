"""Run the fixed same-package kernel profile through original owned commands.

The default CLI is plan-only. An actual campaign needs one new pinned request.
No Python code generator or model/provider is imported. Every attempted command
uses the frozen ordinary-descendant owner. Missing or unknown terminals stop
the campaign; no retry or replacement key exists. A report is descriptive, not
a serialized capability or whole-study qualification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import resource
import stat
import statistics
import struct
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
import hia_kernel_package_profile as profile
import hia_kernel_command_archive as command_archive

SCHEMA = "hepta.hia.kernel-package-campaign.v1"
REQUEST_SCHEMA = "hepta.hia.kernel-package-request.v1"
OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
MAX_OUTPUT_BYTES = 33554432
MAX_IMAGE_BYTES = 67108864
MAX_TOOL_BYTES = 1073741824
MAX_NONPACKAGE_FILES = 192
MAX_DIRECTORIES_PER_READER = 64
DESCRIPTOR_RESERVE = 32
MASK = (1 << 64) - 1
SEED = 0x123456789ABCDEF
# The fixed source filenames and the linked ABI are distinct in the original
# public fixtures: all three v8 span sources export calculate.
BUILD_SYMBOLS = {"scalar": "multiply_add", "sum": "sum_u8", "zero": "all_zero_u8", "copy": "copy_u8"}
NATIVE_SYMBOLS = {"scalar": "multiply_add", "sum": "calculate", "zero": "calculate", "copy": "calculate"}
FROZEN_INPUTS = {
    "benchmarks/hia_verified_kernels/driver_layout.c": {
        "bytes": 8840,
        "sha256": "f93e8d411b38bae2093d5a6e93c834adb2c7d97dc70dd1106f6affe7117af146"
    },
    "benchmarks/hia_verified_kernels/driver.c": {
        "bytes": 5386,
        "sha256": "d3a19775fe32845e3cd2eeaee52a8346415835d4adb796b06ac8fe99006a6626"
    },
    "benchmarks/hia_verified_kernels/PROTOCOL_LAYOUT_V7.json": {
        "bytes": 3718,
        "sha256": "f867238fe16e488b0b05797a913583130163dfaacf2ac6190446b176e0f118d2"
    },
    "benchmarks/hia_verified_kernels/PROTOCOL.json": {
        "bytes": 3939,
        "sha256": "08e0cfb3c5790120ad24dc22fe93e9426fe22a6432b4637bf1673da043b6be1f"
    },
    "benchmarks/hia_verified_kernels/reference_package.cpp": {
        "bytes": 2083,
        "sha256": "75ca6a83107bdb453e37047019840346d33e56ad8dff7c53c55e93420c93ba1c"
    },
    "benchmarks/hia_verified_kernels/reference.c": {
        "bytes": 1132,
        "sha256": "4f119998bb7521ad882033d3d7666e10cce028c84084145aa2039fa9bdbcdf7a"
    },
    "benchmarks/hia_verified_kernels/reference.rs": {
        "bytes": 1305,
        "sha256": "06eca3fbe13a46757d1e5ef9782acab4f30e0d1abb6e8e2693d07021eae6b699"
    },
    "benchmarks/hia_verified_kernels/runtime_package_identity.c": {
        "bytes": 3544,
        "sha256": "3c188492ae959907f36a340d8481829f2364562952d68d628f1019d2ae8cb3f1"
    },
    "examples/hia_verified_kernels/all_zero_u8.hepta": {
        "bytes": 8106,
        "sha256": "b7f22938fbec1a9ccfd5994f0612f59b741478e3a4714f04ea13c1fd94c2d972"
    },
    "examples/hia_verified_kernels/copy_u8.hepta": {
        "bytes": 7679,
        "sha256": "0fdbd906aff925579463c3a8659878ce323e307461e91ba5aaa3b431ccc15c4a"
    },
    "examples/hia_verified_kernels/multiply_add.hepta": {
        "bytes": 1608,
        "sha256": "7a3f4e7bb43708c7fba016670f4a9b8885e5b48ef63560be4dc6f140ccfc1422"
    },
    "examples/hia_verified_kernels/sum_u8.hepta": {
        "bytes": 6815,
        "sha256": "635b9dd19c63b89bca7fe252845ef321b3010b09eb46908ae8cfeb54922ce3b8"
    },
    "tools/hia_kernel_command_archive.py": {
        "bytes": 10335,
        "sha256": "54222dbaeb7a13f300238d2d9c522a2cdaf8ecb57e973add57348095665f7adf"
    },
    "tools/hia_kernel_package_profile.py": {
        "bytes": 32368,
        "sha256": "f339d5025b58d963562827bd7683fb7248a11b0f76fd96681cb72dd5c0fdace1"
    },
    "tools/hia_selfhost_process_owner.py": {
        "bytes": 17601,
        "sha256": "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
    }
}
_COMMAND_TOKEN = object()


class CampaignError(ValueError):
    pass


class UnknownCommand(CampaignError):
    pass


def require(ok, message):
    if not ok:
        raise CampaignError(message)


def strict_json(raw):
    require(type(raw) is bytes, "original bytes required")
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    def constant(value):
        raise CampaignError("nonfinite JSON constant")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _number(value, low, high, label):
    require(type(value) is int and low <= value <= high, label + " out of domain")
    return value


def _hex(value, label):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None, label + " digest")
    return value


def _path(value, label):
    result = profile._absolute(value, label)
    require("\n" not in str(result) and "\r" not in str(result), label + " path has a line break")
    return result


def _deadline():
    return time.monotonic_ns() + profile.READBACK_MAX_NS


def descriptor_requirement(existing):
    _number(existing, 0, 65536, "original open descriptor count")
    return (existing + profile.PACKAGE_MEMBERS + 1 + MAX_NONPACKAGE_FILES
            + 2 * MAX_DIRECTORIES_PER_READER + DESCRIPTOR_RESERVE)


def _source(relative):
    return ROOT / relative


def _create(path, raw, mode=0o600):
    """Write once and bind both the authored descriptor and exact final name."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        with os.fdopen(os.dup(fd), "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1,
                "authored ordinary private file required")
        require(profile._signature(info) == profile._signature(os.stat(path, follow_symlinks=False)),
                "authored output name was replaced")
        return {"physical": list(profile._signature(info)), **profile.pin(raw)}
    finally:
        os.close(fd)


def frozen_request(raw):
    """Validate a data request, without granting package or execution authority."""
    request = strict_json(raw)
    fields = {"schema", "request_id", "package_path", "depot_path", "output_dir", "cpu",
              "tools", "environment", "adapter_sha256", "operator_window"}
    require(type(request) is dict and set(request) == fields and request["schema"] == REQUEST_SCHEMA,
            "complete fixed request schema required")
    require(type(request["request_id"]) is str and
            re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,95}", request["request_id"]) is not None,
            "original request identity required")
    for key in ("package_path", "depot_path", "output_dir"):
        _path(request[key], key)
    require(len({request[k] for k in ("package_path", "depot_path", "output_dir")}) == 3,
            "distinct package/depot/output paths required")
    _number(request["cpu"], 0, 8191, "CPU")
    _hex(request["adapter_sha256"], "adapter")
    require(type(request["tools"]) is dict and set(request["tools"]) == {"cc", "cxx", "rustc", "objdump"},
            "all original reference/tool identities required")
    for name, tool in request["tools"].items():
        require(type(tool) is dict and set(tool) == {"path", "sha256"}, "complete tool pin required")
        _path(tool["path"], name)
        _hex(tool["sha256"], name)
    env = request["environment"]
    require(type(env) is dict and set(env) == {"PATH", "LC_ALL", "LANG", "TZ"}
            and env["LC_ALL"] == env["LANG"] == "C" and env["TZ"] == "UTC",
            "one explicit baseline environment; loader/IFUNC overrides are not admitted")
    require(type(env["PATH"]) is str and env["PATH"] and "\0" not in env["PATH"], "explicit tool PATH")
    for part in env["PATH"].split(":"):
        _path(part, "PATH component")
    window = request["operator_window"]
    require(type(window) is dict and set(window) == {"identity", "scope"}
            and type(window["identity"]) is str and 1 <= len(window["identity"]) <= 256
            and window["scope"] == "operator-coordinated native timing window; no host exclusivity proof",
            "predeclared operator scheduling record required")
    return request


def _owner_closed(result, original, raw, request, command, implementation_sha256):
    """Pure projection of an actually returned owner result; never a capability."""
    require(type(result) is dict and type(original) is dict and type(request) is dict,
            "complete original owner objects required")
    require(result.get("receipt_sha256") == sha256(raw).hexdigest()
            and original == {k: v for k, v in result.items()
                             if k not in ("receipt_sha256", "supervisor_returncode")},
            "returned owner result and complete original receipt differ")
    require(original.get("schema") == request.get("schema") == "hepta.hia.selfhost-process-owner.v1"
            and original.get("request_sha256") == sha256((json.dumps(request, sort_keys=True,
                separators=(",", ":"), allow_nan=False) + "\n").encode()).hexdigest()
            and original.get("implementation_sha256") == request.get("implementation_sha256") == implementation_sha256
            and request.get("command") == command, "original command/request/source binding differs")
    for key in ("qualification_seconds", "cleanup_seconds"):
        require(original.get(key) == request.get(key), "owner budget differs")
    require(type(request["qualification_seconds"]) is int and type(request["cleanup_seconds"]) is int
            and type(request["started_ns"]) is int and type(request["deadline_ns"]) is int
            and request["deadline_ns"] - request["started_ns"] == int(request["qualification_seconds"] * 1e9)
            and 0 < request["qualification_seconds"] <= 120 and request["cleanup_seconds"] == 3,
            "original fixed command and cleanup boundaries differ")
    cleanup = original.get("cleanup", {})
    require(original.get("subreaper_enabled") is True and original.get("qualification_started") is True
            and original.get("event_overflow") is False
            and cleanup.get("complete") is True and cleanup.get("observed_echild") is True
            and cleanup.get("leader_reaped") is True and cleanup.get("deadline_exceeded") is False
            and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == [],
            "actual owner ECHILD and leader cleanup are incomplete")
    _number(result.get("supervisor_returncode"), 0, 255, "owner terminal returncode")
    _number(original.get("returncode"), -255, 255, "original command returncode")
    pid = _number(original.get("qualification_pid"), 1, 1 << 31, "leader PID")
    events = original.get("events")
    require(type(events) is list and events and len(events) <= 16384, "complete owner events required")
    starts = [e for e in events if e.get("kind") == "qualification_started" and e.get("pid") == pid]
    reaps = [e for e in events if e.get("kind") == "owned_child_reaped" and e.get("pid") == pid]
    require(len(starts) == len(reaps) == 1 and reaps[0].get("returncode") == original["returncode"],
            "original leader start/reap chain differs")
    for e in events:
        _number(e.get("monotonic_ns"), request["started_ns"], 1 << 63, "original event time")
    observed = [e for e in events if e.get("kind") == "owned_child_observed" and e.get("pid") == pid]
    require(len(observed) == 1 and type(observed[0].get("start_ticks")) is int
            and observed[0]["start_ticks"] > 0
            and observed[0].get("ppid") == original.get("supervisor_pid")
            and reaps[0].get("start_ticks") == observed[0]["start_ticks"],
            "leader start identity is not linked to its original reap")
    require(starts[0]["monotonic_ns"] <= reaps[0]["monotonic_ns"]
            and [e["monotonic_ns"] for e in events] == sorted(e["monotonic_ns"] for e in events),
            "leader terminal precedes launch or original event order changed")
    _number(cleanup.get("started_ns"), request["started_ns"], 1 << 63, "cleanup start")
    _number(cleanup.get("elapsed_ns"), 0, 3_000_000_000, "cleanup elapsed")
    if original.get("status") == "OWNED_PROCESS_COMPLETED":
        terminal = [e for e in events if e.get("kind") == "qualification_exit_observed" and e.get("pid") == pid]
        require(original.get("returncode") == 0 and result["supervisor_returncode"] == 0
                and original.get("exit_observed_before_deadline") is True
                and original.get("timed_out") is False and len(terminal) == 1
                and terminal[0].get("si_code") == 1 and terminal[0].get("si_status") == 0
                and request["started_ns"] <= terminal[0]["monotonic_ns"] < request["deadline_ns"],
                "completed result lacks actual in-budget exit observation")
        return True
    require(original.get("status") in ("QUALIFICATION_FAILED", "QUALIFICATION_TIMEOUT",
                                       "QUALIFICATION_INTERRUPTED", "OWNER_FAILED"),
            "unknown owner status is not a closed failure")
    return False


class OwnedCommand:
    __slots__ = ("_document", "_stdout", "_stderr", "_physical", "_complete")
    def __init__(self, token, document, stdout, stderr, physical, complete):
        require(token is _COMMAND_TOKEN and type(physical) is profile._Physical,
                "only an original actual owned command can produce this capability")
        self._document, self._stdout, self._stderr = deepcopy(document), stdout, stderr
        self._physical, self._complete = physical, complete
    @property
    def document(self):
        require(not self._physical.failed and not self._physical.closed, "original command custody lost")
        return deepcopy(self._document)
    @property
    def stdout(self):
        self.document
        return self._stdout
    @property
    def stderr(self):
        self.document
        return self._stderr
    @property
    def completed(self):
        self.document
        return self._complete
    def __reduce__(self):
        raise TypeError("actual command capabilities cannot be serialized")


@lru_cache(maxsize=None)
def expected_checksum(mode, length, calls):
    require(mode in ("scalar", "sum", "zero", "copy"), "unknown checksum workload")
    if mode == "copy":
        return (SEED + length * calls) & MASK
    if mode == "zero":
        return (SEED + calls) & MASK
    if mode == "scalar":
        # Exponentiate the affine recurrence [value, iteration, 1] modulo 2^64.
        def multiply(a, b):
            return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) & MASK
                               for j in range(3)) for i in range(3))
        acc = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
        base = ((0x9E3779B97F4A7C15, 1, 0), (0, 1, 1), (0, 0, 1))
        while calls:
            if calls & 1:
                acc = multiply(acc, base)
            base = multiply(base, base)
            calls >>= 1
        return (acc[0][0] * SEED + acc[0][2]) & MASK
    state, values = 0x3C79AC492BA7B653, []
    for unused in range(length + 32):
        state ^= state >> 12
        state ^= (state << 25) & MASK
        state ^= state >> 27
        values.append(((state * 0x2545F4914F6CDD1D) & MASK) >> 56)
    return (SEED + sum(sum(values[offset:offset + length]) *
                       (calls // 16 + (offset <= calls % 16)) for offset in range(1, 17))) & MASK


def _layout(case, value, cpu):
    require(type(value) is dict and value.get("record") == "layout"
            and value.get("schema") == "hia.kernel-layout.phase0.v1"
            and value.get("arena_allocated_before_dlopen") is True
            and value.get("validation_only") is False, "original timing layout required")
    for key in ("mode", "length", "gap", "address_order"):
        require(value.get(key) == case[key], "actual layout differs: " + key)
    require(type(value.get("cpu")) is int and value["cpu"] == cpu
            and value.get("arena_bytes") == 262144 and value.get("page_bytes") == 4096
            and value.get("relative_offsets") == [1, 16], "original CPU/arena domain differs")
    arena = _number(value.get("arena_base"), 1, MASK, "arena base")
    lower = _number(value.get("lower_base"), 1, MASK, "lower base")
    upper = _number(value.get("upper_base"), 1, MASK, "upper base")
    require(arena % 4096 == 0 and lower == arena + 4096 and upper == lower + case["gap"]
            and upper + 65536 + 32 <= arena + 262144, "actual arena address relation differs")
    src, dst = (upper, lower) if case["address_order"] == "src-high" else (lower, upper)
    expected = {"source_base": src, "destination_base": dst, "destination_minus_source": dst - src,
                "source_mod64": src % 64, "destination_mod64": dst % 64,
                "source_mod4096": src % 4096, "destination_mod4096": dst % 4096}
    require(all(type(value.get(k)) is int and value[k] == v for k, v in expected.items()),
            "actual pointer phases/order differ")
    return src, dst


def parse_samples(raw, case, cpu):
    """Pure strict projection of full stdout. It does not certify an execution."""
    require(type(raw) is bytes and raw.endswith(b"\n") and 0 < len(raw) <= MAX_OUTPUT_BYTES,
            "complete terminated stdout required")
    lines = raw.splitlines()
    controlled = case["phase"] == "controlled-layout"
    require(len(lines) == (22 if controlled else 21), "complete fixed sample inventory required")
    records = [strict_json(line) for line in lines]
    layout, samples = (records[0], records[1:]) if controlled else (None, records)
    pointers = _layout(case, layout, cpu) if controlled else None
    calls = case["calls_per_batch"]
    expected = expected_checksum(case["mode"], case["length"], calls)
    fields = {"batch", "elapsed_ns", "calls", "ns_per_call", "checksum"}
    if controlled:
        fields |= {"source_base", "destination_base"}
    for batch, sample in enumerate(samples):
        require(type(sample) is dict and set(sample) == fields
                and type(sample["batch"]) is int and sample["batch"] == batch
                and type(sample["calls"]) is int and sample["calls"] == calls
                and type(sample["elapsed_ns"]) is int and sample["elapsed_ns"] > 0,
                "changed calls, batch, timing or sample fields")
        rate = sample["ns_per_call"]
        require(type(rate) in (int, float) and math.isfinite(rate)
                and abs(rate - sample["elapsed_ns"] / calls) <= 5.1e-10
                and type(sample["checksum"]) is int and sample["checksum"] == expected,
                "timing division or exact independent checksum differs")
        if controlled:
            require((sample["source_base"], sample["destination_base"]) == pointers
                    and type(sample["source_base"]) is type(sample["destination_base"]) is int,
                    "batch pointer identity changed")
    return layout, samples


def unpack_builder(raw):
    """Read, never execute, the exact HIAECP01 packed builder and attached proof."""
    require(type(raw) is bytes and raw.startswith(b"\x7fELF") and len(raw) <= MAX_IMAGE_BYTES,
            "complete original ELF builder bytes required")
    marker = b"HIAECP01"
    start = raw.find(marker)
    require(start >= 0, "original packed implementation marker absent")
    def expand(offset):
        require(raw[offset:offset + 8] == marker and len(raw) - offset >= 16, "packed frame header")
        size, = struct.unpack_from("<Q", raw, offset + 8)
        require(176 <= size <= MAX_IMAGE_BYTES, "bounded expanded native image required")
        offset += 16
        output = bytearray()
        while len(output) < size:
            require(len(raw) - offset >= 16, "packed block header truncated")
            stored, decoded = struct.unpack_from("<2Q", raw, offset)
            offset += 16
            require(0 < stored <= len(raw) - offset and 0 < decoded <= 524288
                    and decoded <= size - len(output), "packed block extent differs")
            decoder = zlib.decompressobj(wbits=-15)
            block = decoder.decompress(raw[offset:offset + stored], decoded + 1)
            require(len(block) == decoded and decoder.eof and not decoder.unused_data
                    and not decoder.unconsumed_tail, "complete bounded packed block differs")
            output.extend(block)
            offset += stored
        require(len(output) == size and output.startswith(b"\x7fELF"), "expanded native ELF differs")
        return bytes(output), offset
    implementation, end = expand(start)
    aligned = (end + 7) & ~7
    require(aligned <= len(raw) and not any(raw[end:aligned]), "attached proof alignment differs")
    prover, end = expand(aligned)
    require(end == len(raw), "unclaimed original builder bytes")
    return {"implementation": profile.pin(implementation), "attached_prover": profile.pin(prover)}



def elf_function(raw, name):
    """Locate one complete defined dynamic function in an original ELF image."""
    require(type(raw) is bytes and 64 <= len(raw) <= MAX_IMAGE_BYTES
            and raw[:7] == b"\x7fELF\x02\x01\x01", "complete little-endian ELF64 required")
    head = struct.unpack_from("<16sHHIQQQI6H", raw)
    require(head[1:4] == (3, 62, 1) and head[8] == 64
            and head[11] == 64 and 0 < head[12] <= 4096, "original ELF shared-image domain differs")
    shoff, shnum = head[6], head[12]
    require(shoff >= 64 and shoff + shnum * 64 <= len(raw), "complete section headers required")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + 64 * i) for i in range(shnum)]
    matches = []
    for section in sections:
        if section[1] != 11:
            continue
        start, size, link, stride = section[4], section[5], section[6], section[9]
        require(stride == 24 and size % 24 == 0 and start + size <= len(raw) and link < shnum,
                "complete dynamic symbols required")
        strings = sections[link]
        require(strings[1] == 3 and strings[4] + strings[5] <= len(raw), "complete dynamic strings required")
        names = raw[strings[4]:strings[4] + strings[5]]
        for offset in range(start, start + size, 24):
            no, info, other, index, address, extent = struct.unpack_from("<IBBHQQ", raw, offset)
            require(no < len(names), "dynamic symbol name outside string table")
            end = names.find(b"\0", no)
            require(end >= no, "unterminated dynamic symbol")
            if names[no:end] != name.encode("ascii"):
                continue
            require((info & 15) == 2 and (info >> 4) in (1, 2) and (other & 3) == 0
                    and 0 < index < shnum and extent > 0, "one visible defined function required")
            body = sections[index]
            require(body[1] == 1 and body[2] & 4 and body[3] <= address
                    and address + extent <= body[3] + body[5], "function outside executable section")
            begin = body[4] + address - body[3]
            require(begin + extent <= len(raw), "function bytes truncated")
            matches.append({"offset": begin, "bytes": extent,
                            "sha256": sha256(raw[begin:begin + extent]).hexdigest()})
    require(len(matches) == 1, "one exact dynamic export required")
    return matches[0]

def inspect_native_report(raw, case, artifact, source, packed):
    """Validate a source-bound command's data projection, without minting proof."""
    document = strict_json(raw)
    require(type(document) is dict and document.get("ok") is True
            and document.get("artifact_sha256") == sha256(artifact).hexdigest()
            and document.get("artifact_bytes") == len(artifact)
            and artifact.startswith(b"\x7fELF"), "native result does not bind complete final ELF")
    mode = case.get("mode")
    require(mode in BUILD_SYMBOLS, "fixed public fixture mode required")
    source_pin = FROZEN_INPUTS["examples/hia_verified_kernels/" + BUILD_SYMBOLS[mode] + ".hepta"]
    require(type(source) is bytes and profile.pin(source) == source_pin,
            "complete original frozen public fixture bytes differ")
    core = strict_json(source)
    expected_schema = "hepta.hia.program.v1" if mode == "scalar" else "hepta.hia.program.v8"
    require(type(core) is dict and core.get("schema") == expected_schema,
            "original public fixture schema differs")
    core_sha = sha256(canonical(core)).hexdigest()
    route = profile.native_route(case["mode"], case["arm"])
    require(route["available_in_source"] and route["producer"] == "installed-hia", "native route differs")
    if case["mode"] != "scalar":
        expected_tail = "byte" if route["isa"] == "sse2" else "endpoints-fast" if case["mode"] == "copy" else "bounded"
        validation = document.get("validation", {})
        require(document.get("schema") == "hepta.hia.verified-simd-build.v1"
                and document.get("selected_strategy") == "simd" and document.get("simd_isa") == route["isa"]
                and type(document.get("simd_unroll")) is int and document["simd_unroll"] == 4
                and document.get("simd_copy_tail") == (expected_tail if case["mode"] == "copy" else None)
                and document.get("simd_reduce_tail") == (None if case["mode"] == "copy" else expected_tail)
                and document.get("status") == "validated_not_executed"
                and document.get("exports") == [NATIVE_SYMBOLS[case["mode"]]]
                and document.get("source_identity", {}).get("core_sha256") == sha256(source).hexdigest()
                and document["source_identity"].get("verifier_sha256") == packed["attached_prover"]["sha256"]
                and validation.get("ok") is True and validation.get("complete") is True
                and validation.get("target_isa") == route["isa"]
                and validation.get("validation_mode") == "closed_instruction_and_control_flow"
                and validation.get("native_execution_observed") is False,
                "actual native SIMD profile/source/checker differs")
        binding = validation.get("image_binding", {})
        at = _number(binding.get("function_text_offset"), 0, len(artifact), "function text offset")
        size = _number(binding.get("function_text_bytes"), 1, len(artifact) - at, "function text extent")
        require(elf_function(artifact, NATIVE_SYMBOLS[case["mode"]]) ==
                {"offset": at, "bytes": size, "sha256": document.get("text_sha256")}
                and document.get("text_sha256") == sha256(artifact[at:at + size]).hexdigest(),
                "actual final function text hash differs")
        _hex(document.get("object_sha256"), "original object")
    else:
        if case["arm"] == "scalar-verified":
            require(document.get("schema") == "hepta.hia.verified-scalar-build.v1"
                    and document.get("selected_strategy") == "scalar"
                    and document.get("export") == "multiply_add"
                    and document.get("source_identity", {}).get("supplied_safe_core_prover_sha256")
                        == packed["attached_prover"]["sha256"]
                    and document.get("machine_proof", {}).get("obligations_proven") == 5,
                    "native scalar supplied-byte proof is incomplete")
            validation = document.get("validation", {})
            obligations = [
                {"name": "caller_contract_nonvacuous", "result": "sat"},
                {"name": "machine_memory_access_bounds", "result": "unsat"},
                {"name": "sysv_stack_alignment_and_preservation", "result": "unsat"},
                {"name": "all_inputs_reach_a_terminal_model_outcome", "result": "unsat"},
                {"name": "core_to_final_image_return_abort_and_caller_bytes", "result": "unsat"},
            ]
            function = elf_function(artifact, "multiply_add")
            binding = validation.get("image_binding", {})
            require(validation.get("schema") == "hepta.hia.safe-core-machine-validation.v1"
                    and validation.get("ok") is True and validation.get("complete") is True
                    and validation.get("validation_mode") == "independent_supplied_bytes"
                    and validation.get("obligations") == obligations
                    and validation.get("unproved_obligations") == []
                    and binding.get("final_image_sha256") == sha256(artifact).hexdigest()
                    and binding.get("supplied_object_sha256") == document.get("object_sha256")
                    and binding.get("function_text_sha256") == function["sha256"]
                    and validation.get("source_identity", {}).get("supplied_core_sha256") == sha256(source).hexdigest(),
                    "scalar proof binds different original bytes or lacks the five original terminal roles")
            for claim in ("foreign_pointer_provenance_or_liveness_proved",
                          "machine_checked_isa_refinement_proved",
                          "serialized_receipt_authorizes_execution",
                          "timing_or_side_channels_proved", "whole_language_soundness_proved"):
                require(document.get("claims", {}).get(claim) is False, "scalar claim scope was upgraded")
        else:
            require(document.get("kind") == "shared"
                    and document.get("implementation_sha256") == packed["implementation"]["sha256"],
                    "ordinary direct compiler implementation differs")
        # The actual public source and final ELF remain physically bound.
        for key in ("core_sha256", "input_sha256"):
            if key in document:
                require(document[key] == core_sha, "canonical primitive source differs")
    return document


def runtime_projection(raw, expected_libraries, cpu):
    """Parse actual untimed-probe stdout, retaining raw maps as physical joins."""
    marker = b"\n---ORIGINAL-PROCESS-MAPS---\n"
    require(type(raw) is bytes and raw.count(marker) == 1 and raw.endswith(b"\n"),
            "complete original runtime/maps output required")
    head, maps = raw.split(marker)
    document = strict_json(head)
    require(type(document) is dict and set(document) ==
            {"schema", "affinity", "cpuid", "glibc_version", "memcpy_path",
             "memcpy_ifunc_offset", "libraries"} and
            document["schema"] == "hepta.hia.kernel-package-runtime.v1"
            and document["affinity"] == [cpu] and document["libraries"] == expected_libraries,
            "original runtime probe domain differs")
    isa = profile.highest_common_isa(document["cpuid"], [cpu])
    require(type(document["glibc_version"]) is str and
            re.fullmatch("[0-9]+(?:[.][0-9]+)+", document["glibc_version"]), "actual glibc version required")
    _path(document["memcpy_path"], "observed memcpy runtime")
    _number(document["memcpy_ifunc_offset"], 1, 1 << 32, "actual IFUNC offset")
    rows = []
    for line in maps.decode("utf-8").splitlines():
        parts = line.split(maxsplit=5)
        require(len(parts) in (5, 6), "complete original process map line required")
        region, permissions, offset, device, inode = parts[:5]
        require(re.fullmatch("[0-9a-f]+-[0-9a-f]+", region)
                and re.fullmatch("[r-][w-][x-][ps]", permissions)
                and re.fullmatch("[0-9a-f]+", offset)
                and re.fullmatch("[0-9a-f]+:[0-9a-f]+", device)
                and inode.isdigit(), "original map fields differ")
        start, end = [int(v, 16) for v in region.split("-")]
        require(start < end, "empty original map")
        if len(parts) == 5 or not parts[5].startswith("/"):
            require(int(inode) == 0, "unnamed file mapping is not accepted")
            continue
        name = parts[5]
        require(not name.endswith(" (deleted)") and "\\" not in name, "deleted or escaped mapping is not admitted")
        path = _path(name, "loaded runtime file")
        require(int(inode) > 0, "file mapping has no original inode")
        rows.append({"path": str(path), "start": start, "end": end, "permissions": permissions,
                     "offset": int(offset, 16), "major": int(device.split(":")[0], 16),
                     "minor": int(device.split(":")[1], 16), "inode": int(inode)})
    require(rows, "original file mappings missing")
    require(all(path in {r["path"] for r in rows} for path in expected_libraries),
            "an exact supplied library was not mapped by the original probe")
    return document, rows, isa


def interval_union(rows):
    """Known same-monotonic-clock coverage only; no deadline/absence endpoints."""
    intervals = []
    for row in rows:
        start = _number(row["start_ns"], 0, 1 << 63, "actual interval start")
        end = _number(row["end_ns"], start, 1 << 63, "actual interval end")
        intervals.append((start, end))
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return {"intervals": [{"start_ns": a, "end_ns": b} for a, b in merged],
            "covered_ns": sum(b - a for a, b in merged),
            "complete_economic_cost": None}


def held_receipt_descriptors(physical, output):
    """Observe still-open receipt descriptors; this grants no owner authority."""
    require(type(physical) is profile._Physical, "actual ordinary byte-custody reader required")
    rows, known_open, complete = [], 0, True
    for path, record in physical.files.items():
        name = Path(path)
        if (name.name not in command_archive.NAMES or name.parent.parent != output
                or re.fullmatch(r"command-[0-9]{5}", name.parent.name) is None):
            continue
        row = {"path": path, "descriptor": record.fd, "command_directory": name.parent.name}
        try:
            actual = profile._signature(os.fstat(record.fd))
            row.update(observed_open=True, current_physical=list(actual),
                       matches_original_physical=actual == record.physical)
            known_open += 1
        except OSError as error:
            row.update(observed_open=None, error={"type": type(error).__name__, "errno": error.errno})
            complete = False
        rows.append(row)
    return {"known_observed_open": known_open, "complete": complete,
            "exact_open_count": known_open if complete else None,
            "files": rows, "observed_before_caller_finally": True,
            "grants_owner_or_economic_completion": False}


class _Campaign:
    def __init__(self, request, request_raw, output, package, physical, owner, boot, initial_affinity):
        require(type(package) is profile.PackageReadback, "actual complete package capability required")
        self.request, self.raw, self.output = request, request_raw, output
        self.package, self.physical, self.owner = package, physical, owner
        self.boot, self.initial_affinity = boot, initial_affinity
        self.report = profile.initial_report()
        self.report.update(schema=SCHEMA, request=deepcopy(request), request_sha256=sha256(request_raw).hexdigest(),
                           package_binding=package.binding, commands=[], builds={}, runtime_observations=[],
                           complete=False, execution_complete=False, qualified=False, native_execution_started=False,
                           provider_calls=0, private_tasks_read=0, host={}, source_identity=deepcopy(FROZEN_INPUTS))
        self.report["clock"] = {"kind": "linux-monotonic-ns", "boot_sha256": sha256(boot).hexdigest()}
        self.closed_commands = []
        self.archived_commands = []
        self.report["receipt_archive"] = []
        self.aliases = {}
        self.all_libraries = []
        self.runtime_complete = None
        self.started_ns = time.monotonic_ns()
        self._journal_sequence = 0
        self._saved_rows, self._saved_commands, self._saved_fields = {}, {}, {}

    def save(self):
        # Every durable projection is append-only. A prior running/failure
        # projection is never replaced by a later state or a replacement key.
        changed_rows, changed_commands, changed_fields = [], [], {}
        for key, saved, changes in (("cases", self._saved_rows, changed_rows),
                                    ("commands", self._saved_commands, changed_commands)):
            for index, value in enumerate(self.report[key]):
                digest = sha256(canonical(value)).hexdigest()
                if saved.get(index) != digest:
                    changes.append({"index": index, "value": deepcopy(value)})
                    saved[index] = digest
        for key, value in self.report.items():
            if key in ("cases", "commands"):
                continue
            digest = sha256(canonical(value)).hexdigest()
            if self._saved_fields.get(key) != digest:
                changed_fields[key] = deepcopy(value)
                self._saved_fields[key] = digest
        projection = {"schema": SCHEMA + ".journal", "sequence": self._journal_sequence,
                      "request_sha256": sha256(self.raw).hexdigest(), "fields": changed_fields,
                      "cases": changed_rows, "commands": changed_commands}
        _create(self.output / f"projection-{self._journal_sequence:05d}.json", profile.wire(projection))
        self._journal_sequence += 1

    def capture(self, path, *, expected=None, maximum=MAX_IMAGE_BYTES, retain=False, authored=None):
        path = _path(path, "original captured file")
        key = str(path)
        if authored is not None:
            require(profile._signature(os.stat(path, follow_symlinks=False)) == tuple(authored["physical"]),
                    "authored file identity changed before complete capture")
            require(expected == {k: authored[k] for k in ("bytes", "sha256")}, "authored byte pin differs")
        if key in self.physical.files:
            captured = self.physical.files[key]
            require(expected is None or expected == {"bytes": captured.bytes, "sha256": captured.sha256},
                    "conflicting pin for one original file")
            require(profile._signature(os.fstat(captured.fd)) == captured.physical ==
                    profile._signature(os.stat(path, follow_symlinks=False)), "original captured file replaced")
            if retain:
                raw, digest = self.physical._read(captured.fd, captured.bytes, _deadline(), True)
                require(digest == captured.sha256 and profile._signature(os.fstat(captured.fd)) == captured.physical,
                        "original captured bytes changed")
                return raw
            return None
        require(len(self.physical.files) < MAX_NONPACKAGE_FILES, "bounded active non-package file domain exceeded")
        raw = self.physical.capture(path, maximum, _deadline(), expected=expected, retain=retain)
        require(len(self.physical.directories) <= MAX_DIRECTORIES_PER_READER,
                "bounded active source/tool directory domain exceeded")
        if authored is not None:
            require(self.physical.files[key].physical == tuple(authored["physical"]),
                    "authored original descriptor/path identity was replaced")
        return raw

    def resolve_tool(self, spelling):
        # Conventional tool symlinks retain their complete original link
        # identities. Invocation preserves the spelling/argv[0] when needed.
        path = _path(spelling, "original tool spelling")
        current = path
        chain = []
        for unused in range(40):
            info = os.lstat(current)
            if not stat.S_ISLNK(info.st_mode):
                break
            target = os.readlink(current)
            chain.append({"path": str(current), "physical": list(profile._signature(info)), "target": target})
            current = Path(target) if target.startswith("/") else current.parent / target
        else:
            raise CampaignError("tool symlink depth exceeded")
        resolved = path.resolve(strict=True)
        for item in chain:
            require(profile._signature(os.lstat(item["path"])) == tuple(item["physical"])
                    and os.readlink(item["path"]) == item["target"], "tool link changed during observation")
        previous = self.aliases.setdefault(str(path), {"resolved": str(resolved), "links": chain})
        require(previous == {"resolved": str(resolved), "links": chain}, "original tool alias changed")
        self.capture(resolved, maximum=MAX_TOOL_BYTES)
        return resolved

    def check(self):
        require(Path("/proc/sys/kernel/random/boot_id").read_bytes() == self.boot,
                "original monotonic clock boot changed")
        require(os.sched_getaffinity(0) == {self.request["cpu"]}, "original one-CPU affinity changed")
        for path, row in self.aliases.items():
            require(str(Path(path).resolve(strict=True)) == row["resolved"], "original tool target changed")
            for link in row["links"]:
                require(profile._signature(os.lstat(link["path"])) == tuple(link["physical"])
                        and os.readlink(link["path"]) == link["target"], "original tool link changed")
        self.physical.check(_deadline())
        deadline = _deadline()
        for original in self.archived_commands:
            original.check_files(deadline_ns=deadline)

    def execute(self, command, role, *, seconds=120):
        require(type(command) is list and command and all(type(x) is str and x and "\0" not in x for x in command),
                "one exact shell-free command required")
        require(type(seconds) is int and 0 < seconds <= 120, "original command allowance exceeded")
        require(os.sched_getaffinity(0) == {self.request["cpu"]}
                and Path("/proc/sys/kernel/random/boot_id").read_bytes() == self.boot, "clock/affinity drift")
        index = len(self.report["commands"])
        require(index < len(self.report["cases"]) + 128, "fixed campaign command inventory exceeded")
        directory = self.output / f"command-{index:05d}"
        directory.mkdir(mode=0o700, exist_ok=False)
        envelope = {"schema": SCHEMA + ".command", "campaign_request_sha256": sha256(self.raw).hexdigest(),
                    "index": index, "argv": command, "role": role, "qualification_seconds": seconds,
                    "cleanup_seconds": 3, "cpu": self.request["cpu"],
                    "clock": self.report["clock"], "environment": self.request["environment"]}
        authored = _create(directory / "INTENT.json", profile.wire(envelope))
        self.capture(directory / "INTENT.json", expected=profile.pin(profile.wire(envelope)), maximum=262144,
                     authored=authored)
        item = {"index": index, "status": "UNKNOWN", "intent": envelope,
                "actual_outer_interval": {"start_ns": time.monotonic_ns(), "end_ns": None},
                "owner": None, "originals": {}, "owner_closed": False, "complete_economic_cost": None}
        self.report["commands"].append(item)
        self.save()
        self.report["native_execution_started"] = True
        try:
            result = self.owner.run_owned(command, cwd=ROOT, env=self.request["environment"],
                stdout_path=directory / "stdout", stderr_path=directory / "stderr",
                receipt_path=directory / "OWNER.json", qualification_seconds=seconds, cleanup_seconds=3)
        except BaseException as error:
            item["actual_outer_interval"]["end_ns"] = time.monotonic_ns()
            item["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
            self.save()
            raise UnknownCommand("original dispatch did not return a verifiable terminal") from error
        item["actual_outer_interval"]["end_ns"] = time.monotonic_ns()
        item["owner"] = deepcopy(result)
        try:
            original_raw = self.capture(directory / "OWNER.json", maximum=4194304, retain=True)
            request_raw = self.capture(directory / "OWNER.json.request.json", maximum=262144, retain=True)
            original, request = strict_json(original_raw), strict_json(request_raw)
            complete = _owner_closed(result, original, original_raw, request, command, OWNER_SHA256)
            require(request["cwd"] == str(ROOT) and request["env"] == self.request["environment"]
                    and request["qualification_seconds"] == seconds
                    and request["parent_pid"] == os.getpid()
                    and original.get("parent_pid") == os.getpid(),
                    "owner changed original caller, cwd, environment or allowance")
            for key, name in (("stdout_path", "stdout"), ("stderr_path", "stderr"), ("receipt_path", "OWNER.json")):
                require(request.get(key) == str(directory / name), "original owner output path differs")
            stdout = self.capture(directory / "stdout", maximum=MAX_OUTPUT_BYTES, retain=True)
            stderr = self.capture(directory / "stderr", maximum=MAX_OUTPUT_BYTES, retain=True)
            owner_stdout = self.capture(directory / "OWNER.json.stdout.log", maximum=MAX_OUTPUT_BYTES, retain=True)
            owner_stderr = self.capture(directory / "OWNER.json.stderr.log", maximum=MAX_OUTPUT_BYTES, retain=True)
            item["originals"] = {name: profile.pin(raw) for name, raw in (
                ("OWNER.json", original_raw), ("OWNER.json.request.json", request_raw),
                ("stdout", stdout), ("stderr", stderr),
                ("OWNER.json.stdout.log", owner_stdout), ("OWNER.json.stderr.log", owner_stderr))}
            item["owner_closed"] = True
            item["status"] = "COMPLETED" if complete else "FAILED"
            item["original_owner_request"] = request
            item["original_owner_terminal"] = original
            # The owner/source/request chain above has already established
            # this original terminal. Byte archiving itself grants no owner
            # authority. Reopening later must match every original tuple and
            # every byte; no historical command keeps seven extra open FDs.
            self.report["descriptor_custody"]["maximum_observed_open"] = max(
                self.report["descriptor_custody"]["maximum_observed_open"],
                len(os.listdir("/proc/self/fd")))
            archived = command_archive.freeze_directory(
                self.physical, self.output, directory, deadline_ns=_deadline())
            self.archived_commands.append(archived)
            item["archived_receipts"] = archived.document
            self.report["receipt_archive"].append(archived.document)
            self.report["descriptor_custody"]["maximum_observed_open"] = max(
                self.report["descriptor_custody"]["maximum_observed_open"],
                len(os.listdir("/proc/self/fd")))
            command_cap = OwnedCommand(_COMMAND_TOKEN, item, stdout, stderr, self.physical, complete)
            self.closed_commands.append(command_cap)
            self.save()
            return command_cap
        except BaseException as error:
            # Prefix bytes can still grow after an unknown owner. Never call
            # them EOF, authorize tokens, or continue to another native cell.
            item["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
            item["status"] = "UNKNOWN"
            self.save()
            raise UnknownCommand("original command/owner evidence is unresolved") from error

    def success(self, command, role, *, seconds=120):
        result = self.execute(command, role, seconds=seconds)
        require(result.completed, "closed original command failed: " + role)
        return result

    def tool(self, name):
        supplied = self.request["tools"][name]
        resolved = self.resolve_tool(supplied["path"])
        row = self.physical.files[str(resolved)]
        require(row.sha256 == supplied["sha256"], "actual tool does not match original request pin")
        return supplied["path"]

    def runtime(self, probe, libraries, label):
        command = self.success([str(probe), *libraries], "runtime-observation:" + label)
        require(command.stderr == b"", "runtime probe wrote unexpected diagnostics")
        document, rows, isa = runtime_projection(command.stdout, libraries, self.request["cpu"])
        files = {}
        for row in rows:
            path = Path(row["path"])
            self.capture(path)
            captured = self.physical.files[str(path)]
            require((os.major(captured.physical[0]), os.minor(captured.physical[0]), captured.physical[1]) ==
                    (row["major"], row["minor"], row["inode"]), "loaded map differs from captured file inode")
            files[str(path)] = {"bytes": captured.bytes, "sha256": captured.sha256,
                               "physical": list(captured.physical)}
        libc = self.resolve_tool(document["memcpy_path"])
        require(str(libc) in files, "actual memcpy runtime has no original file mapping")
        require(any(r["path"] == str(libc) and "x" in r["permissions"] for r in rows),
                "actual memcpy runtime is not executable-mapped")
        value = {"document": document, "loaded_file_inventory": files, "raw_maps": rows,
                 "command_index": command.document["index"], "highest_hia_route": isa}
        self.report["runtime_observations"].append(value)
        self.save()
        return value

    def discover_toolchain(self):
        tools = {name: self.tool(name) for name in ("cc", "cxx", "rustc", "objdump")}
        details = {}
        for name, command in tools.items():
            result = self.success([command, "--version"], "tool-version:" + name, seconds=10)
            details[name] = {"path": command, "resolved_path": str(self.resolve_tool(command)),
                             "version_stdout": result.stdout.decode("utf-8"),
                             "version_command": result.document["index"], "components": []}
        for name, components in (("cc", ("cc1", "as", "collect2", "ld")),
                                 ("cxx", ("cc1plus", "as", "collect2", "ld"))):
            for component in components:
                result = self.success([tools[name], "-print-prog-name=" + component],
                                      "tool-component:" + name + ":" + component, seconds=10)
                spelling = result.stdout.decode("utf-8").strip()
                require(spelling and "\n" not in spelling, "one original frontend path required")
                if not Path(spelling).is_absolute():
                    candidates = [Path(part) / spelling for part in self.request["environment"]["PATH"].split(":")]
                    candidates = [p for p in candidates if p.is_file() and os.access(p, os.X_OK)]
                    require(candidates, "reported frontend not found in the frozen PATH")
                    spelling = str(candidates[0])
                resolved = self.resolve_tool(spelling)
                details[name]["components"].append({"name": component, "path": spelling,
                    "resolved_path": str(resolved), "sha256": self.physical.files[str(resolved)].sha256,
                    "command_index": result.document["index"]})
        result = self.success([tools["rustc"], "--print", "sysroot"], "rust-sysroot", seconds=10)
        sysroot = _path(result.stdout.decode("utf-8").strip(), "actual Rust sysroot")
        compiler = self.resolve_tool(str(sysroot / "bin/rustc"))
        # This profile requires the actual compiler entry, not an unidentified
        # rustup proxy. Its original driver spelling remains in the receipt.
        require(compiler == self.resolve_tool(tools["rustc"]), "supply the actual Rust compiler behind its launcher")
        details["rustc"]["actual_compiler"] = {"path": str(compiler), "sha256": self.physical.files[str(compiler)].sha256}
        frontends = sorted({p for pattern in ("librustc_driver*.so*", "libLLVM*.so*")
                            for p in (sysroot / "lib").glob(pattern)})
        require(1 <= len(frontends) <= 32, "bounded actual Rust driver/runtime inventory required")
        details["rustc"]["driver_runtime_files"] = []
        for frontend in frontends:
            resolved = self.resolve_tool(str(frontend))
            details["rustc"]["driver_runtime_files"].append(
                {"path": str(frontend), "resolved_path": str(resolved),
                 "bytes": self.physical.files[str(resolved)].bytes,
                 "sha256": self.physical.files[str(resolved)].sha256})
        self.report["toolchain"] = details
        self.save()
        return tools

    def perform(self):
        tools = self.discover_toolchain()
        sources = ROOT / "benchmarks/hia_verified_kernels"
        driver = self.output / "driver"
        layout_driver = self.output / "driver-layout"
        probe = self.output / "runtime-probe"
        for src, target, flags in ((sources / "driver.c", driver, ["-O3", "-std=c11"]),
                (sources / "driver_layout.c", layout_driver, ["-O3", "-std=c11"]),
                (sources / "runtime_package_identity.c", probe, ["-O2", "-march=x86-64", "-std=c11"])):
            self.success([tools["cc"], *flags, str(src), "-ldl", "-o", str(target)], "preparation:" + target.name)
            self.capture(target)
        early = self.runtime(probe, [], "before-builds")
        highest = early["highest_hia_route"]
        primary = {"policy": "same actual host-native ISA ceiling; no identical-instruction-set claim",
                   "highest_hia_route": highest, "cpuid": early["document"]["cpuid"],
                   "affinity": [self.request["cpu"]], "hia_keys": profile.primary_keys(highest),
                   "reference_arms": ["cpp", "rust"], "fixed_before_any_timed_case": True,
                   "raw_runtime_command_index": early["command_index"]}
        authored = _create(self.output / "PRIMARY-DOMAIN.json", profile.wire(primary))
        self.capture(self.output / "PRIMARY-DOMAIN.json", expected=profile.pin(profile.wire(primary)), maximum=262144,
                     authored=authored)
        self.report["primary_comparison_domain"] = primary
        builder = self.capture(self.package.member_path("hia-build-object"),
            expected={k: self.package.members["hia-build-object"][k] for k in ("bytes", "sha256")}, retain=True)
        packed = unpack_builder(builder)
        self.report["packed_builder"] = packed
        libraries = {}
        for arm, tool, name in (("c", "cc", "reference.c"), ("cpp", "cxx", "reference_package.cpp"),
                                ("rust", "rustc", "reference.rs")):
            case = next(c for c in profile.inventory() if c["arm"] == arm)
            output = self.output / ("reference-" + arm + ".so")
            result = self.success(profile.command_for(case, source=sources / name, output=output,
                                                      compiler=tools[tool]), "reference-compilation:" + arm)
            self.capture(output)
            libraries[("reference", arm)] = output
            self.report["builds"][arm] = {"command_index": result.document["index"],
                "file": str(output), "pin": {"bytes": self.physical.files[str(output)].bytes,
                                             "sha256": self.physical.files[str(output)].sha256},
                "independent_machine_proof": None}
        rank = {"sse2": 0, "avx2": 1, "avx512": 2}
        ordered = []
        for row in self.report["cases"]:
            route = row["route"]
            if not route["available_in_source"] or route["producer"] != "installed-hia":
                continue
            if route.get("isa") in rank and rank[route["isa"]] > rank[highest]:
                row["status"] = "UNSUPPORTED_HOST_ISA"
                continue
            key = (row["mode"], row["arm"])
            if key not in ordered:
                ordered.append(key)
        for mode, arm in ordered:
            case = next(c for c in profile.inventory() if (c["mode"], c["arm"]) == (mode, arm))
            source = ROOT / "examples/hia_verified_kernels" / (BUILD_SYMBOLS[mode] + ".hepta")
            output = self.output / (mode + "-" + arm + ".so")
            result = self.execute(profile.command_for(case, source=source, output=output, package=self.package),
                                  "native-compilation-and-internal-validation:" + mode + ":" + arm)
            build_key = mode + ":" + arm
            self.report["builds"][build_key] = {"command_index": result.document["index"], "status": result.document["status"]}
            if not result.completed:
                for row in self.report["cases"]:
                    if (row["mode"], row["arm"]) == (mode, arm):
                        row["status"] = "BUILD_FAILED"
                        row["attempt"] = {"build_command_index": result.document["index"]}
                self.save()
                raise CampaignError("original native build failed: " + build_key)
            require(result.stderr == b"", "native build emitted unexpected diagnostics")
            artifact = self.capture(output, retain=True)
            source_raw = self.capture(source, expected=FROZEN_INPUTS[str(source.relative_to(ROOT))], retain=True)
            document = inspect_native_report(result.stdout, case, artifact, source_raw, packed)
            require(document.get("output") == str(output), "native report output path differs")
            libraries[(mode, arm)] = output
            self.report["builds"][build_key].update(file=str(output), pin=profile.pin(artifact), report=document,
                externally_retained_internal_object_and_query_inventory_complete=False)
            self.save()
        all_libraries = sorted({str(path) for path in libraries.values()})
        self.all_libraries = all_libraries
        for binary in [driver, layout_driver, probe, *map(Path, all_libraries)]:
            self.success([tools["objdump"], "-d", str(binary)], "disassembly:" + binary.name)
        before = self.runtime(probe, all_libraries, "before-timing")
        require(before["highest_hia_route"] == highest and
                before["document"]["cpuid"] == early["document"]["cpuid"], "CPU/OS ISA changed before timing")
        self.check()
        self.package.check_files(deadline_ns=_deadline())
        self.report["primary_native_runtime_binding"] = {"before_timing": before["command_index"],
            "required_after_timing": True, "same_exact_instruction_subset_claim": False,
            "lower_isa_rows_are_primary": False}
        self.save()
        for index, row in enumerate(self.report["cases"]):
            if row["status"] != "NOT_ATTEMPTED":
                continue
            key = ("reference", row["arm"]) if row["arm"] in ("c", "cpp", "rust") else (row["mode"], row["arm"])
            require(key in libraries, "fixed available row has no original build")
            library = libraries[key]
            symbol = "reference_" + ("madd" if row["mode"] == "scalar" else row["mode"]) if key[0] == "reference" else NATIVE_SYMBOLS[row["mode"]]
            actual_driver = layout_driver if row["phase"] == "controlled-layout" else driver
            argv = [str(actual_driver), row["mode"], str(library), symbol, "21",
                    str(row["calls_per_batch"]), str(row["length"])]
            if row["phase"] == "controlled-layout":
                argv += [str(row["gap"]), row["address_order"]]
            row["status"] = "UNKNOWN"
            row["attempt"] = {"command_index": len(self.report["commands"]), "original_case_key": row["key"]}
            self.save()
            result = self.execute(argv, "measurement:" + str(index))
            row["attempt"]["command_index"] = result.document["index"]
            if not result.completed:
                row["status"] = "FAILED"
                self.save()
                raise CampaignError("original measurement command failed")
            require(result.stderr == b"", "measurement emitted unexpected diagnostics")
            layout, samples = parse_samples(result.stdout, row, self.request["cpu"])
            row.update(status="COMPLETED_OBSERVATION", samples=samples, library=str(library), symbol=symbol,
                       layout_observation=layout, median_ns_per_call=statistics.median(s["ns_per_call"] for s in samples),
                       max_ns_per_call=max(s["ns_per_call"] for s in samples),
                       costs={"original_command_index": result.document["index"]})
            self.save()
        after = self.runtime(probe, all_libraries, "after-timing")
        require(after["document"] == before["document"] and
                after["loaded_file_inventory"] == before["loaded_file_inventory"],
                "actual runtime/IFUNC/CPU or complete loaded files changed during timing")
        self.check()
        self.package.check_files(deadline_ns=_deadline())
        self.report["primary_native_runtime_binding"]["after_timing"] = after["command_index"]
        self.report["primary_native_runtime_binding"]["complete"] = True
        self.report["execution_complete"] = True
        # Unsupported original profiles and externally missing proof objects
        # are still denominator entries. Successful observed rows do not grant
        # whole-matrix, study, hardware or economic qualification.
        self.report["status"] = "UNSETTLED"

    def finalize(self, error=None):
        end = time.monotonic_ns()
        self.report["profile_observed_interval"] = {"start_ns": self.started_ns, "end_ns": end,
            "scope": "this active caller through pre-final-accounting and serialization observation",
            "terminal_and_final_serialization_complete": False}
        if error is not None:
            self.report["status"] = "UNKNOWN" if isinstance(error, UnknownCommand) else "UNSETTLED"
            self.report["error"] = {"type": type(error).__name__, "message": str(error)[:4096]}
        operations = [deepcopy(c["actual_outer_interval"]) for c in self.report["commands"]
                      if c["actual_outer_interval"]["end_ns"] is not None]
        operations += deepcopy(self.physical.operations)
        operations += deepcopy(self.package.costs["read_only_operations"])
        for original in self.archived_commands:
            operations += deepcopy(original.costs["read_only_operations"])
        operations.append(deepcopy(self.report["profile_observed_interval"]))
        if "source_preparation_interval" in self.report:
            operations.append(deepcopy(self.report["source_preparation_interval"]))
        self.report["known_cost_coverage"] = interval_union(operations)
        self.report["known_cost_coverage"]["components"] = operations
        self.report["known_cost_coverage"]["nested_owner_and_proof_wall_not_added_again"] = True
        self.report["cost_obligations"] = [
            "original outer caller terminal and its final serialization",
            "deployment and prior preparation outside this captured episode",
            "separate internal native proof cost: only enclosing actual build is measured",
            "model work outside this no-provider episode, if any",
        ]
        self.report["descriptor_custody"]["archived_command_count"] = len(self.archived_commands)
        self.report["descriptor_custody"]["archived_receipt_files"] = len(self.archived_commands) * len(command_archive.NAMES)
        held = held_receipt_descriptors(self.physical, self.output)
        self.report["descriptor_custody"]["held_historical_receipt_fds"] = held["exact_open_count"]
        self.report["descriptor_custody"]["held_receipt_descriptor_observation"] = held
        self.report["provider_calls"] = 0
        self.report["original_case_denominator"] = 2281
        self.report["denominator"] = 2489
        self.report["all_failed_unknown_unsupported_rows_retained"] = len(self.report["cases"]) == 2489
        self.report["complete"] = self.report["qualified"] = False
        self.report["complete_economic_cost"] = None
        self.save()
        _create(self.output / "RESULT.json", profile.wire(self.report))
        return deepcopy(self.report)


def run_original(request_path, expected_request_sha256):
    """One new original request; existing output means stop, never resume/retry."""
    _hex(expected_request_sha256, "original request")
    request_path = _path(request_path, "original request")
    started = time.monotonic_ns()
    physical = profile._Physical()
    package = None
    state = None
    old_affinity = None
    try:
        original_fd_count = len(os.listdir("/proc/self/fd"))
        required_fds = descriptor_requirement(original_fd_count)
        original_limits = resource.getrlimit(resource.RLIMIT_NOFILE)
        require(original_limits[0] == resource.RLIM_INFINITY or original_limits[0] >= required_fds,
                "bounded original byte-custody domain exceeds the existing descriptor allowance; no limit is raised")
        raw = physical.capture(request_path, 262144, _deadline(), retain=True)
        require(sha256(raw).hexdigest() == expected_request_sha256, "original complete request pin differs")
        request = frozen_request(raw)
        implementation = Path(__file__).resolve()
        require(sha256(implementation.read_bytes()).hexdigest() == request["adapter_sha256"],
                "source-bound adapter differs from original request")
        physical.capture(implementation, 1048576, _deadline(),
                         expected={"bytes": implementation.stat().st_size, "sha256": request["adapter_sha256"]})
        for relative, expected in FROZEN_INPUTS.items():
            physical.capture(_source(relative), expected["bytes"], _deadline(), expected=expected)
        owner_path = _source("tools/hia_selfhost_process_owner.py")
        require(physical.files[str(owner_path)].sha256 == OWNER_SHA256, "frozen original owner source differs")
        spec = importlib.util.spec_from_file_location("hia_kernel_package_original_owner", owner_path)
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        require(owner.__file__ == str(owner_path)
                and sha256(owner_path.read_bytes()).hexdigest() == OWNER_SHA256, "loaded owner source changed")
        boot = Path("/proc/sys/kernel/random/boot_id").read_bytes()
        require(re.fullmatch(rb"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n?", boot) is not None,
                "complete original boot identity required")
        old_affinity = os.sched_getaffinity(0)
        require(request["cpu"] in old_affinity, "selected CPU outside original allowed affinity")
        output = _path(request["output_dir"], "new output")
        output.mkdir(mode=0o700, parents=False, exist_ok=False)
        require(stat.S_IMODE(output.stat().st_mode) == 0o700 and output.stat().st_uid == os.getuid(),
                "new private original output directory required")
        authored_request = _create(output / "REQUEST.json", raw)
        package = profile.read_package(request["package_path"], request["depot_path"], deadline_ns=_deadline())
        require(len(package._physical.files) == profile.PACKAGE_MEMBERS + 1
                and len(package._physical.directories) <= MAX_DIRECTORIES_PER_READER,
                "exact package/member descriptor domain differs")
        os.sched_setaffinity(0, {request["cpu"]})
        state = _Campaign(request, raw, output, package, physical, owner, boot, sorted(old_affinity))
        state.report["descriptor_custody"] = {
            "original_limits": list(original_limits), "limits_changed": False,
            "original_open_count": original_fd_count, "required_available_soft_limit": required_fds,
            "actual_package_files": len(package._physical.files),
            "actual_package_directories": len(package._physical.directories),
            "maximum_nonpackage_files": MAX_NONPACKAGE_FILES,
            "maximum_directories_per_reader": MAX_DIRECTORIES_PER_READER,
            "reserved_descriptors": DESCRIPTOR_RESERVE,
            "maximum_observed_open": len(os.listdir("/proc/self/fd")),
            "historical_receipts": "closed after original terminal; complete original tuple and bytes rechecked on reopening",
        }
        state.capture(output / "REQUEST.json", expected=profile.pin(raw), maximum=262144, authored=authored_request)
        interpreter = state.resolve_tool(sys.executable)
        actual_interpreter = Path("/proc/self/exe").resolve(strict=True)
        require(interpreter == actual_interpreter and
                profile._signature(os.stat(interpreter)) == profile._signature(os.stat("/proc/self/exe")),
                "original running Python interpreter and owner launcher differ")
        machine = state.capture(Path("/etc/machine-id"), maximum=4096, retain=True)
        require(re.fullmatch(rb"[0-9a-f]{32}\n?", machine) is not None, "complete original machine identity required")
        state.report["host"] = {"node": os.uname().nodename, "machine": os.uname().machine,
            "machine_id_sha256": sha256(machine).hexdigest(),
            "boot_sha256": sha256(boot).hexdigest(), "initial_affinity": sorted(old_affinity),
            "actual_affinity": sorted(os.sched_getaffinity(0)), "python": str(interpreter),
            "operator_window": request["operator_window"], "exclusive_cpu_ownership_proved": False}
        require(state.report["host"]["machine"] == "x86_64", "original profile requires x86_64")
        state.report["source_preparation_interval"] = {"start_ns": started, "end_ns": time.monotonic_ns(),
            "scope": "actual original request/source/package/setup work before campaign dispatch",
            "no_renewed_business_allowance": True}
        state.save()
        try:
            state.perform()
        except BaseException as error:
            return state.finalize(error)
        return state.finalize()
    finally:
        if old_affinity is not None:
            os.sched_setaffinity(0, old_affinity)
        if package is not None:
            package.close()
        physical.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-original", action="store_true")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args(argv)
    if not args.run_original:
        require(args.request is None and args.request_sha256 is None, "request is only used by explicit --run-original")
        print(json.dumps(profile.initial_report(), sort_keys=True))
        return 0
    require(args.request is not None and args.request_sha256 is not None, "one complete original pinned request required")
    result = run_original(args.request, args.request_sha256)
    print(json.dumps({"status": result["status"], "execution_complete": result["execution_complete"],
                      "qualified": False, "denominator": result["denominator"],
                      "complete_economic_cost": None, "output": result["request"]["output_dir"]}, sort_keys=True))
    return 0 if result["execution_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
