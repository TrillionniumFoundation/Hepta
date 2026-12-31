"""Exact source transport for the current HIACAP01 artifact-capture product.

The two original Linux sources remain separate inputs. Only the unresolved
application call and the read helper's local symbol are projected into the
flat adapter. No pathname, syscall, errno, file bound or policy result changes.
"""
from __future__ import annotations

import hashlib
import struct

POLICY = "examples/hia_bootstrap/agent_artifact_capture.hepta"
PACKER = "examples/hia_bootstrap/agent_artifact_capture_packer.hepta"
START = "tools/hia_agent_artifact_capture_start.S"
READ = "tools/hia_agent_artifact_capture_read.S"
IMPLEMENTATION = "tools/hia_current_worker_artifact_capture.py"
MATERIALS = (POLICY, PACKER, START, READ)
PRODUCT = "hia-agent-artifact-capture"
PROFILE = "current-B3-agent-artifact-capture-v1"
FRAME = b"HIACPK01"
MAX_IMAGE = 1 << 20
MAX_CAPTURE = 8 << 20
HOLE = "capture_policy_hole"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def adapter_source(start, reader):
    """Resolve one internal symbol and expose exactly one original CALL hole."""
    require(type(start) is bytes and type(reader) is bytes
            and 0 < len(start) <= 65536 and 0 < len(reader) <= 65536,
            "complete bounded capture transport sources required")
    changes = (
        (b" call pager_hia_entry\n", b" .byte 0xe8\n" + HOLE.encode() + b":\n .long 0\n"),
        (b" call capture_read_to_limit\n", b" call .Lcapture_read_to_limit\n"),
    )
    original = start
    for old, new in changes:
        require(start.count(old) == 1 and new not in start,
                "original capture application/read call differs")
        start = start.replace(old, new)
    old, new = b"capture_read_to_limit:\n", b"capture_read_to_limit:\n.Lcapture_read_to_limit:\n"
    require(reader.count(old) == 1 and new not in reader,
            "original capture read helper entry differs")
    selected_reader = reader.replace(old, new)
    restored = start
    for before, after in reversed(changes):
        require(restored.count(after) == 1, "capture transport projection is ambiguous")
        restored = restored.replace(after, before)
    require(restored == original and selected_reader.replace(new, old) == reader,
            "capture transport projection did not preserve the original bytes")
    require(b".set HIA_COMPONENT_EMBEDDED_OBJECTS,1" not in start,
            "direct entry must not undo a static-linker CALL frame")
    return start + b"\n.text\n" + selected_reader


def pack_request(image):
    require(type(image) is bytes and 0 < len(image) < MAX_IMAGE,
            "complete bounded capture application image required")
    raw = FRAME + struct.pack("<Q", len(image)) + image
    require(len(raw) <= MAX_IMAGE, "capture pack request exceeds original native bound")
    return raw


def verify_product(binary, image, binding):
    from tools.hia_native_adapter_binding import verify_adapter
    from tools.qualify_hia_selfhost_cli import inspect_executable

    require(type(binary) is bytes and type(image) is bytes,
            "complete capture ELF and application bytes required")
    verify_adapter(binary, image, binding, entries=(0,))
    result = inspect_executable(binary)
    require(result["entry"] == 0x4000b0 and not result["dynamic_loader"],
            "capture product must retain the direct static Linux entry")
    return result


def source_identity(start, reader):
    selected = adapter_source(start, reader)
    return {
        "start_sha256": hashlib.sha256(start).hexdigest(),
        "read_sha256": hashlib.sha256(reader).hexdigest(),
        "projected_transport_sha256": hashlib.sha256(selected).hexdigest(),
        "application_protocol": "HIACAP01", "pack_protocol": FRAME.decode("ascii"),
        "argument_count": 4, "capture_limit_bytes": MAX_CAPTURE,
        "runtime_python_or_libc": False,
    }
