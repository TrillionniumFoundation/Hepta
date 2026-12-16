"""Closed transport for the explicit current-Core native component pipeline.

This is data framing and readback. It never maps code, runs a component or
establishes a cold/installed/compiler-correctness qualification. The complete
current source and module requests are admitted separately before execution.
"""
from __future__ import annotations

from hashlib import sha256
import struct

PACK_MAGIC = int.from_bytes(b"HICBPK01", "little")
INPUT_MAGIC = int.from_bytes(b"HICBIP01", "little")
RESULT_MAGIC = int.from_bytes(b"HICBRS01", "little")
PROFILE = "hia.current-core-component-pipeline.v1-linux-x86_64"
PACK_SCHEMA = "hepta.hia.current-core-component-pipeline-build.v1"
ROLE_NAMES = ("frontend", "object", "linker")
CALL_ROLES = (1, 2, 1, 2, 3)
CALL_NAMES = ("frontend0", "object0", "frontend1", "object1", "link")
SEGMENTS = ("request", "frontend0", "object0", "frontend1", "object1", "link_frame", "linked")
IMAGE_LIMIT = 1 << 20
WIRE_LIMIT = 8 << 20
LINK_LIMIT = 8 << 20
FRONTEND_OUTPUT_BYTES = 16 << 20
FRONTEND_WORKSPACE_BYTES = (64 << 20) + 64
LINK_WORKSPACE_BYTES = 16 << 20
PACK_LIMIT = 3 * IMAGE_LIMIT + 4096
RESULT_HEADER_BYTES = 448
RESULT_LIMIT = RESULT_HEADER_BYTES + WIRE_LIMIT + 4 * IMAGE_LIMIT + 2 * LINK_LIMIT
ENTRY = b".hia_budget_core_v1_r6m7m7_r3_e0e_p03.f0"
LINK_MAGIC = int.from_bytes(b"HIACPL01", "little")
ABI_MAGIC = int.from_bytes(b"HIACPA01", "little")
ELF_FLAGS = int.from_bytes(b"HCP1", "little")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "full byte string required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def request_frame(first, second):
    require(type(first) is bytes and type(second) is bytes,
            "two complete module JSON byte strings required")
    require(0 < len(first) <= WIRE_LIMIT and 0 < len(second) <= WIRE_LIMIT
            and 64 + len(first) + len(second) <= WIRE_LIMIT,
            "complete two-module request exceeds unchanged 8 MiB bound")
    return struct.pack("<8Q", INPUT_MAGIC, 1, 2, len(first), len(second), 0, 0, 0) + first + second


def split_request(raw):
    require(type(raw) is bytes and 66 <= len(raw) <= WIRE_LIMIT,
            "invalid complete current-Core pipeline request extent")
    words = struct.unpack_from("<8Q", raw)
    require(words[:3] == (INPUT_MAGIC, 1, 2) and words[5:] == (0, 0, 0)
            and 0 < words[3] <= WIRE_LIMIT and 0 < words[4] <= WIRE_LIMIT
            and words[3] <= len(raw) - 64 and words[4] == len(raw) - 64 - words[3],
            "two-module request header/complete extents differ")
    return raw[64:64 + words[3]], raw[64 + words[3]:]


def pack_frame(images):
    require(type(images) is tuple and len(images) == 3
            and all(type(raw) is bytes and 0 < len(raw) <= IMAGE_LIMIT for raw in images),
            "three ordered bounded raw-flat images required")
    return struct.pack("<8Q", PACK_MAGIC, 1, 3, *(len(raw) for raw in images), 0, 0) + b"".join(images)


def result_data(raw, *, expected_request):
    """Decode exact retained output, including a reported semantic refusal.

    A truncated result, a signal or missing native output never manufactures a
    completed call. Only returned rows are observations; these are not signed
    receipts or a replacement for actual owner/process/source custody.
    """
    require(type(raw) is bytes and RESULT_HEADER_BYTES <= len(raw) <= RESULT_LIMIT,
            "pipeline result is absent, truncated or outside its bound")
    require(type(expected_request) is bytes and len(expected_request) <= WIRE_LIMIT,
            "original request required")
    header = struct.unpack_from("<8Q", raw)
    require(header[:2] == (RESULT_MAGIC, 1) and header[2] in (0, 2, 3)
            and header[5:] == (7, 5, 0) and 0 <= header[4] <= header[3] <= 5,
            "pipeline result header differs")
    calls = []
    seen_unstarted = False
    for index, role in enumerate(CALL_ROLES):
        row = struct.unpack_from("<8Q", raw, 64 + index * 64)
        require(row[:2] == (index + 1, role) and row[2] in (0, 1)
                and row[3] in (0, 1) and row[3] <= row[2] and row[7] == 0,
                "pipeline call ordinal/role/state differs")
        if seen_unstarted:
            require(row[2] == 0, "pipeline call order was skipped")
        if not row[2]:
            seen_unstarted = True
            require(row[3:7] == (0, 0, 0, 0), "unstarted call has manufactured fields")
        if row[2] and not row[3]:
            require(row[5:7] == (0, 0), "unreturned call has manufactured result")
        calls.append({"name": CALL_NAMES[index], "role": ROLE_NAMES[role - 1],
                      "started": bool(row[2]), "returned": bool(row[3]),
                      "input_bytes": row[4], "return_word": row[5], "output_bytes": row[6]})
    require(sum(row["started"] for row in calls) == header[3]
            and sum(row["returned"] for row in calls) == header[4],
            "actual call counts differ from retained rows")
    lengths = struct.unpack_from("<8Q", raw, 384)
    require(lengths[7] == 0, "result extent table has a foreign reserved word")
    maxima = (WIRE_LIMIT, IMAGE_LIMIT, IMAGE_LIMIT, IMAGE_LIMIT, IMAGE_LIMIT, LINK_LIMIT, LINK_LIMIT)
    parts, offset = {}, RESULT_HEADER_BYTES
    for name, size, maximum in zip(SEGMENTS, lengths[:7], maxima, strict=True):
        require(size <= maximum and size <= len(raw) - offset, "result segment exceeds its exact extent")
        parts[name] = raw[offset:offset + size]
        offset += size
    require(offset == len(raw) and parts["request"] == expected_request,
            "complete output or original request bytes differ")
    require([len(parts[n]) for n in ("frontend0", "object0", "frontend1", "object1", "linked")]
            == [row["output_bytes"] for row in calls], "call/result extent binding differs")
    status = header[2]
    if status == 0:
        require(header[3:5] == (5, 5) and all(row["returned"] for row in calls),
                "success requires all five actual returns")
        first, second = split_request(expected_request)
        expected_inputs = (len(first), len(parts["frontend0"]), len(second),
                           len(parts["frontend1"]), len(parts["link_frame"]))
        require(tuple(row["input_bytes"] for row in calls) == expected_inputs
                and all(row["return_word"] == row["output_bytes"] for row in calls)
                and all(len(parts[n]) >= 64 for n in SEGMENTS[1:5])
                and len(parts["linked"]) >= 4096 + 256,
                "successful native inputs/returns are incomplete")
        from .hia_current_budgeted_core_native import packet_assembly, public_entry_symbol, unpack_linked
        require(public_entry_symbol("f0", 3) == ENTRY, "actual public entry source differs")
        assemblies = {name: packet_assembly(parts[name]) for name in ("frontend0", "frontend1")}
        objects = (parts["object0"], parts["object1"])
        expected_frame = (struct.pack("<4Q", LINK_MAGIC, 2, len(ENTRY), 3) + ENTRY
                          + b"".join(struct.pack("<Q", len(obj)) + obj for obj in objects))
        require(parts["link_frame"] == expected_frame,
                "actual native link frame differs from its complete retained objects")
        image, descriptor, binding = unpack_linked(parts["linked"], objects, ENTRY, 3)
    else:
        assemblies, image, descriptor, binding = {}, None, None, None
        require(header[3] < 5 or any(row["return_word"] != row["output_bytes"] for row in calls)
                or header[4] == 5, "invalid refusal state")
    return {"status": "NATIVE_PIPELINE_RETURNED" if status == 0 else "NATIVE_PIPELINE_REFUSED",
            "exit_status": status, "calls": calls, "segments": parts,
            "segment_pins": {name: pin(value) for name, value in parts.items()},
            "assemblies": assemblies, "image": image, "descriptor": descriptor, "binding": binding,
            "produced_target_executed": False, "installed_worker_qualified": False,
            "whole_compiler_qualified": False}
