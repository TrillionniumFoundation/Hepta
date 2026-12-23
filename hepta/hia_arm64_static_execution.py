"""Explicit Android AArch64 static scalar execution protocol.

The live child maps one complete RX page interval from a sealed supplied ELF.
Its READY echo is checked and freshly proved before this owner sends GO.
Neither a serialized validation receipt nor a public VerifiedProgram authorizes
an invocation. This is not an Agent execution/adoption profile or a proof of
ELF startup, Android, the observer, all AAPCS64, or the complete instruction set.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import re
import struct
from . import hia_arm64_linked_validation as linked
from . import hia_arm64_object_validation as original
from .hia_arm64_final_image import TARGET, bind_arm64_scalar_final_image
from .hia_arm64_pie_validation import _original_proof_join
from .hia_program import execute_program

PROFILE = "hepta.hia.android-arm64-static-sealed-scalar-execution.v1"
MEMFD_SEALS = 63
MEMFD_MODE = 0o100777
MAX_FINAL_BYTES = 256 * 1024
MAP_ALIGNMENT = 65536
MAX_RX_BYTES = 131072
STACK_BYTES = 65536
STACK_FRAME_BYTES = 96
MAX_CASES = 64
MAX_MAPS_BYTES = 128 * 1024
WALL_SECONDS = 20
CPU_SECONDS = 10
CLEANUP_SECONDS = 3
PROOF_TIMEOUT_MS = 15000
REQUEST = struct.Struct("<8s12Q32s")
FRAME = struct.Struct("<8s13Q")
OBSERVATION = struct.Struct("<16Q")
REQUEST_MAGIC = b"HIAASX1\0"
READY_MAGIC = b"HIAARDY1"
DONE_MAGIC = b"HIAADON1"
GO = b"HIA_ARM64_GO_V1\n"
U64 = (1 << 64) - 1
SOURCE_FILES = (
    "hepta/hia_arm64_static_execution.py",
    "tools/android_arm64_static_execution_owner.c",
    "tools/android_arm64_static_execution_owner.S",
    "tools/android_arm64_static_execution_owner.ld",
    "tools/hia_arm64_static_execution_wire.h",
    "tools/qualify_hia_android_arm64_static_execution.py",
)


class Arm64StaticExecutionRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Arm64StaticExecutionRejected("E_HIA_ARM64_STATIC_EXECUTION: " + message)


def source_identity():
    import stat
    root = Path(__file__).resolve().parents[1]
    result = {}
    def physical(row):
        return {"device": row.st_dev, "inode": row.st_ino, "mode": row.st_mode,
                "links": row.st_nlink, "bytes": row.st_size,
                "mtime_ns": row.st_mtime_ns, "ctime_ns": row.st_ctime_ns}
    for name in SOURCE_FILES:
        path = root / name
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_mode == 0o100644, "ordinary single-link canonical observer source required")
        record = original.capture_regular(path, 1024 * 1024, original.Budget(PROOF_TIMEOUT_MS))
        require(physical(path.lstat()) == physical(before), "observer source changed during capture")
        result[name] = {**record, "physical": physical(before)}
    return result


def _inputs(source, obj, final, cases, target, profile, nonce):
    require(type(nonce) is bytes and len(nonce) == 32 and any(nonce),
            "one fresh, nonzero 32-byte invocation nonce is required")
    require(type(target) is str and target == TARGET and type(profile) is str and profile == PROFILE,
            "one explicit Android static scalar execution profile is required")
    require(type(obj) is bytes and type(final) is bytes and 64 <= len(final) <= MAX_FINAL_BYTES,
            "bounded immutable object and final bytes required")
    checked, function, _ = original._core(source, original.Budget(PROOF_TIMEOUT_MS))
    bound = bind_arm64_scalar_final_image(obj, final, function["name"], target)
    b = bound.binding
    map_bytes = (b["load_file_bytes"] + MAP_ALIGNMENT - 1) // MAP_ALIGNMENT * MAP_ALIGNMENT
    # Map one complete 64 KiB-aligned interval at its declared static address.
    # MAP_FIXED_NOREPLACE must leave other mappings untouched. No clipping,
    # relocation, or inferred load bias is admitted by this first owner.
    require(b["load_file_offset"] == 0 and b["load_virtual_address"] == 0x400000
            and b["load_alignment"] == MAP_ALIGNMENT and b["load_memory_bytes"] == b["load_file_bytes"]
            and 0 < b["load_file_bytes"] <= map_bytes <= MAX_RX_BYTES and map_bytes <= len(final)
            and 0 <= b["function_file_offset"] <= b["load_file_bytes"] - b["function_bytes"]
            and b["function_virtual_address"] == 0x400000 + b["function_file_offset"],
            "only the static 0x400000, file-zero, complete 64 KiB-aligned RX interval is supported")
    require(type(cases) is list and 1 <= len(cases) <= MAX_CASES, "bounded nonempty cases required")
    packed = bytearray()
    widths = [original.WIDTHS[p["type"]] for p in function["params"]]
    result_width = original.WIDTHS[function["returns"][0]]
    for row in cases:
        require(type(row) is dict and set(row) == {"arguments", "expected"}
                and type(row["arguments"]) is list and len(row["arguments"]) == len(widths)
                and all(type(v) is int and 0 <= v <= U64 for v in row["arguments"])
                and type(row["expected"]) is int and 0 <= row["expected"] < 1 << result_width,
                "cases require exact unsigned words and result width")
        logical = [value & ((1 << width) - 1) for value, width in zip(row["arguments"], widths)]
        observed = execute_program(checked, function["name"], logical, max_steps=128)
        require(observed["status"] == "returned" and observed["values"] == [row["expected"]],
                "expected result differs from fresh Core execution")
        padded = row["arguments"] + [0] * (6 - len(widths))
        packed.extend(struct.pack("<7Q", *padded, row["expected"]))
    header = REQUEST.pack(REQUEST_MAGIC, len(final), b["load_segment_index"],
        b["load_file_offset"], b["load_virtual_address"], b["load_file_bytes"], map_bytes,
        b["function_file_offset"], b["function_bytes"], len(widths), result_width, len(cases), 0, nonce)
    return checked, bound, header + final + bytes(packed)


def request_bytes(source, obj, final, cases, *, nonce, target=TARGET, profile=PROFILE):
    """Create a bounded wire request. It does not authorize or execute code."""
    return _inputs(source, obj, final, cases, target, profile, nonce)[2]


_MAP = re.compile(rb"([0-9a-f]+)-([0-9a-f]+) ([r-][w-][x-][ps]) ([0-9a-f]+) "
                  rb"([0-9a-f]+):([0-9a-f]+) ([0-9]+)(?: [^\0\n]*)?\n")


def _mapping(raw, identity, b):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_MAPS_BYTES, "complete bounded kernel maps required")
    at, previous, cursor, ranges = 0, 0, 0, []
    map_bytes = (b["load_file_bytes"] + MAP_ALIGNMENT - 1) // MAP_ALIGNMENT * MAP_ALIGNMENT
    start, end = b["load_virtual_address"], b["load_virtual_address"] + map_bytes
    device = identity["device_major"], identity["device_minor"], identity["inode"]
    while at < len(raw):
        match = _MAP.match(raw, at)
        require(match is not None, "malformed or incomplete kernel map record")
        at = match.end()
        lo, hi = int(match[1], 16), int(match[2], 16)
        offset, major, minor, inode = int(match[4], 16), int(match[5], 16), int(match[6], 16), int(match[7], 10)
        require(0 <= previous <= lo < hi <= U64 and all(0 <= x <= U64 for x in
                (offset, major, minor, inode)), "kernel maps overlap, reorder or overflow")
        previous = hi
        same_file = (major, minor, inode) == device
        if same_file and b"x" in match[3]:
            require(start <= lo < hi <= end, "extra executable alias of sealed image")
        if hi <= start or lo >= end:
            continue
        left, right = max(start, lo), min(end, hi)
        require(left == start + cursor and right > left and match[3] == b"r-xp" and same_file
                and offset + left - lo == b["load_file_offset"] + cursor,
                "complete loaded RX mapping identity, permissions or offset differs")
        ranges.append({"start_offset": cursor, "bytes": right - left,
                       "file_offset": offset + left - lo, "permissions": "r-xp"})
        cursor += right - left
    require(cursor == map_bytes, "actual mapping does not cover the complete executable interval")
    return ranges


def frame_bytes_limit():
    return FRAME.size + REQUEST.size + MAX_FINAL_BYTES + MAX_CASES * 56 + MAX_MAPS_BYTES + MAX_RX_BYTES


def split_frame(data, magic):
    require(type(data) is bytes and FRAME.size <= len(data) <= frame_bytes_limit(), "bounded complete frame required")
    values = FRAME.unpack_from(data)
    require(values[0] == magic, "owner phase differs")
    payload_bytes, maps_bytes, rx_bytes = values[1:4]
    require(0 < maps_bytes <= MAX_MAPS_BYTES and rx_bytes in (MAP_ALIGNMENT, MAX_RX_BYTES)
            and payload_bytes <= REQUEST.size + MAX_FINAL_BYTES + MAX_CASES * 56
            and len(data) == FRAME.size + payload_bytes + maps_bytes + rx_bytes,
            "owner frame lengths differ")
    at = FRAME.size
    payload = data[at:at + payload_bytes]
    at += payload_bytes
    maps = data[at:at + maps_bytes]
    rx = data[at + maps_bytes:]
    identity = dict(zip(("device_major", "device_minor", "inode", "seals",
                         "entry_address", "pid", "mode", "file_bytes",
                         "stack_address", "stack_bytes"), values[4:]))
    require(identity["inode"] > 0 and identity["pid"] > 0 and identity["seals"] == MEMFD_SEALS
            and identity["mode"] == MEMFD_MODE,
            "exact six-seal anonymous Android memfd identity required")
    return payload, maps, rx, identity


def _stack_mapping(raw, identity):
    start, size = identity["stack_address"], identity["stack_bytes"]
    require(type(start) is int and 0 < start <= U64 - STACK_BYTES and start % 16 == 0
            and size == STACK_BYTES, "one bounded aligned private caller stack required")
    end, at, cursor, previous, ranges = start + size, 0, 0, 0, []
    while at < len(raw):
        match = _MAP.match(raw, at)
        require(match is not None, "complete stack kernel map record required")
        at = match.end()
        lo, hi = int(match[1], 16), int(match[2], 16)
        offset, major, minor, inode = int(match[4], 16), int(match[5], 16), int(match[6], 16), int(match[7], 10)
        require(0 <= previous <= lo < hi <= U64, "ordered nonwrapping stack maps required")
        previous = hi
        if hi <= start or lo >= end:
            continue
        left, right = max(start, lo), min(end, hi)
        require(left == start + cursor and right > left and match[3] == b"rw-p"
                and (offset, major, minor, inode) == (0, 0, 0, 0),
                "complete private anonymous RW nonexecutable caller stack required")
        ranges.append({"start_offset": cursor, "bytes": right - left, "permissions": "rw-p"})
        cursor += right - left
    require(cursor == size, "caller stack mapping is incomplete")
    return {"address": start, "bytes": size, "entry_sp": end - STACK_FRAME_BYTES,
            "required_frame_bytes": 576, "private_anonymous_rw": True, "ranges": ranges}


def _frame(data, magic, wire, final, bound, count):
    payload, maps, rx, identity = split_frame(data, magic)
    b = bound.binding
    require(identity["file_bytes"] == len(final) and
            identity["entry_address"] == b["function_virtual_address"],
            "actual entry address or complete sealed file extent differs")
    require(rx == final[b["load_file_offset"]:b["load_file_offset"] + (
                (b["load_file_bytes"] + MAP_ALIGNMENT - 1) // MAP_ALIGNMENT * MAP_ALIGNMENT)],
            "every loaded executable page byte must equal the supplied final image")
    if magic == READY_MAGIC:
        require(payload == wire, "sealed READY input differs from original source-bound request")
    else:
        require(len(payload) == count * OBSERVATION.size, "complete call observations required")
    ranges = _mapping(maps, identity, b)
    stack = _stack_mapping(maps, identity)
    return payload, {"schema": "hepta.hia.android-arm64-static-live-binding.v1",
        "identity": identity, "executable_ranges": ranges, "caller_stack": stack,
        "loaded_executable_bytes": len(rx), "loaded_executable_sha256": sha256(rx).hexdigest(),
        "entry_file_offset": b["function_file_offset"],
        "final_image_sha256": sha256(final).hexdigest(),
        "complete_sealed_file_readback": True, "complete_live_rx_readback": True,
        "kernel_maps_sha256": sha256(maps).hexdigest(),
        "serialized_evidence_is_authority": False}


def authorize_ready(source, obj, final, cases, ready, *, query_directory, nonce,
                    target=TARGET, profile=PROFILE):
    """Freshly prove the sealed READY subject before an owned GO write.

    This returns diagnostics. The execution owner calls this itself, owns its
    live child's pipe, and accepts no prior record authorizing another child.
    """
    before = source_identity()
    checked, bound, wire = _inputs(source, obj, final, cases, target, profile, nonce)
    _, observed = _frame(ready, READY_MAGIC, wire, final, bound, len(cases))
    proof = linked.validate_arm64_linked_function(source, obj, final, target=target,
        profile=linked.PROFILE, timeout_ms=PROOF_TIMEOUT_MS, query_directory=query_directory)
    require(type(proof) is dict and proof.get("ok") is True
            and proof.get("status") == "linked_function_smt_validated_not_executed"
            and proof.get("schema") == linked.SCHEMA and proof.get("profile") == linked.PROFILE
            and proof.get("target") == target
            and proof.get("input_sha256") == sha256(source).hexdigest()
            and proof.get("core_sha256") == checked.sha256
            and proof.get("object_sha256") == sha256(obj).hexdigest()
            and proof.get("final_image_sha256") == sha256(final).hexdigest()
            and proof.get("linked_binding") == bound.binding
            and proof.get("checker_before") == proof.get("checker_after") and bool(proof.get("checker_before")),
            "fresh complete Core/object/final relation required; unknown or unsupported cannot send GO")
    nested = proof.get("object_validation")
    require(type(nested) is dict and nested.get("ok") is True
            and nested.get("status") == "smt_validated_not_executed"
            and nested.get("scope", {}).get("final_image_checked") is False
            and nested.get("scope", {}).get("loaded_image_checked") is False
            and nested.get("object_binding") == bound.object_binding
            and nested.get("core_sha256") == checked.sha256
            and nested.get("input_sha256") == sha256(source).hexdigest()
            and nested.get("object_sha256") == sha256(obj).hexdigest()
            and nested.get("target") == target,
            "original five-obligation semantic subject differs")
    try:
        _original_proof_join(nested, bound)
    except (RuntimeError, ValueError, KeyError, TypeError) as exc:
        raise Arm64StaticExecutionRejected("E_HIA_ARM64_STATIC_EXECUTION: original fresh proof join refused") from exc
    require(source_identity() == before, "observer source changed before authorization")
    return {"schema": "hepta.hia.android-arm64-static-fresh-authorization-diagnostic.v1",
            "profile": profile, "target": target, "proof": proof,
            "loaded_before": observed, "observer_source_identity": before,
            "native_calls": 0, "serialized_evidence_is_authority": False}


def check_done(source, obj, final, cases, ready, done, *, nonce, target=TARGET, profile=PROFILE):
    """Check complete original raw child frames. This grants no new authority."""
    _, bound, wire = _inputs(source, obj, final, cases, target, profile, nonce)
    _, before = _frame(ready, READY_MAGIC, wire, final, bound, len(cases))
    payload, after = _frame(done, DONE_MAGIC, wire, final, bound, len(cases))
    require({k: v for k, v in before.items() if k != "kernel_maps_sha256"} ==
            {k: v for k, v in after.items() if k != "kernel_maps_sha256"},
            "sealed identity or complete loaded RX changed during invocation")
    observations = []
    for index, case in enumerate(cases):
        row = OBSERVATION.unpack_from(payload, index * OBSERVATION.size)
        require(row[0] == case["expected"] and row[1] == row[2] and row[1] % 16 == 0
                and row[1] == before["caller_stack"]["entry_sp"] and row[1] >= 576 and row[14] == row[15]
                and all(row[reg - 16] == (0x13579bdf24680000 | reg) for reg in range(19, 30)),
                "native full x0, aligned SP, x18 or integer callee state differs")
        observations.append({"case": index, "full_x0": str(row[0]),
                             "abi_words": [str(x) for x in row]})
    return {"loaded_before": before, "loaded_after": after, "observations": observations,
            "completed_calls": len(cases), "whole_abi_proved": False,
            "whole_final_executable_semantics_proved": False,
            "mcp_arm_execution_enabled": False, "serialized_evidence_is_authority": False}


class _Pipes:
    """One real owned local transport process, held unreaped through cleanup."""
    def __init__(self, argv, deadline):
        import os
        import selectors
        import subprocess
        self.deadline = deadline
        self.process = None
        self.selector = selectors.DefaultSelector()
        self.stdout, self.stderr = bytearray(), bytearray()
        self.pending, self.sent = b"", 0
        self.output_eof = self.error_eof = False
        try:
            self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, start_new_session=True)
            for name in ("stdin", "stdout", "stderr"):
                os.set_blocking(getattr(self.process, name).fileno(), False)
            self.selector.register(self.process.stdout, selectors.EVENT_READ, "stdout")
            self.selector.register(self.process.stderr, selectors.EVENT_READ, "stderr")
        except BaseException:
            if self.process is None:
                self.selector.close()
            else:
                self.close()
            raise

    def terminal(self):
        import os
        # Do not use poll(): retaining this child until the last group signal
        # prevents PID/process-group reuse from turning cleanup into authority.
        return os.waitid(os.P_PID, self.process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)

    def pump(self, *, wait=True):
        import os
        import selectors
        import time
        remaining = self.deadline - time.monotonic()
        require(remaining > 0, "original 20-second owner wall budget expired")
        events = self.selector.select(min(0.1, remaining) if wait else 0)
        for key, _ in events:
            if key.data == "stdin":
                try:
                    count = os.write(key.fd, self.pending[self.sent:])
                except BlockingIOError:
                    continue
                require(count > 0, "owned request/authorization write failed")
                self.sent += count
                if self.sent == len(self.pending):
                    self.selector.unregister(self.process.stdin)
                    self.pending = b""
                continue
            try:
                data = os.read(key.fd, 65536)
            except BlockingIOError:
                continue
            if not data:
                self.selector.unregister(key.fileobj)
                if key.data == "stdout":
                    self.output_eof = True
                else:
                    self.error_eof = True
                continue
            output = self.stdout if key.data == "stdout" else self.stderr
            limit = 2 * frame_bytes_limit() if key.data == "stdout" else 65536
            require(len(output) + len(data) <= limit, "bounded complete owner output exceeded")
            output.extend(data)
        return len(events)

    def await_authorization_boundary(self):
        for _ in range(32):
            if not self.pump(wait=False):
                break
        else:
            require(False, "owner emitted unbounded output before GO")
        require(not self.stdout and not self.stderr and not self.output_eof
                and self.terminal() is None,
                "owner output or terminal state preceded fresh authorization")

    def supply(self, payload, *, close=False):
        import selectors
        require(type(payload) is bytes and payload and not self.pending,
                "one original owned pipe write at a time")
        self.sent = 0
        require(self.terminal() is None, "owner ended before fresh request/authorization")
        self.pending = payload
        self.selector.register(self.process.stdin, selectors.EVENT_WRITE, "stdin")
        while self.pending:
            self.pump()
        if close:
            self.process.stdin.close()

    def frame(self, magic):
        while len(self.stdout) < FRAME.size:
            require(not self.output_eof, "owner ended without a complete frame")
            self.pump()
        words = FRAME.unpack_from(self.stdout)
        require(words[0] == magic, "original owner phase differs")
        require(words[1] <= REQUEST.size + MAX_FINAL_BYTES + MAX_CASES * 56
                and 0 < words[2] <= MAX_MAPS_BYTES
                and words[3] in (MAP_ALIGNMENT, MAX_RX_BYTES), "owner frame extent is unsupported")
        size = FRAME.size + sum(words[1:4])
        require(size <= frame_bytes_limit(), "owner frame exceeds its original bounds")
        while len(self.stdout) < size:
            require(not self.output_eof, "truncated original owner frame")
            self.pump()
        result = bytes(self.stdout[:size])
        del self.stdout[:size]
        return result

    def finish(self):
        import time
        while not (self.output_eof and self.error_eof and self.terminal() is not None):
            self.pump()
        require(not self.stdout and not self.stderr, "unexpected trailing owner output")
        code = self.process.wait(timeout=max(0.001, self.deadline - time.monotonic()))
        require(code == 0, "original shell-v2 owner did not exit successfully")
        return code

    def close(self):
        import os
        import signal
        import time
        cleanup = {"leader_reaped": False, "local_group_signals": [], "error": None}
        try:
            try:
                self.process.stdin.close()
            except (OSError, ValueError):
                pass
            if self.process.returncode is None:
                # The original direct child is still held, even if it exited.
                # Never signal a PID or group taken from serialized evidence.
                self.terminal()
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try:
                        os.killpg(self.process.pid, sig)
                        cleanup["local_group_signals"].append(int(sig))
                    except ProcessLookupError:
                        pass
                self.process.wait(timeout=CLEANUP_SECONDS)
            cleanup["leader_reaped"] = self.process.returncode is not None
        except Exception as exc:
            cleanup["error"] = {"type": type(exc).__name__, "message": str(exc)}
        finally:
            self.selector.close()
            for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
                try:
                    stream.close()
                except OSError:
                    pass
        return cleanup


def _run_owned_adb(source, obj, final, cases, argv, output, *, expected_adb_sha256):
    """Private CLI transport owner; no supplied proof or loaded receipt input.

    The public qualification CLI binds device, observer executable and tools.
    This function always owns a new adb shell-v2 process and performs its own
    fresh proof between READY and GO. Its return alone is not a device proof.
    """
    import json
    import os
    import stat
    import sys
    import time
    require(sys.platform == "linux" and hasattr(os, "WNOWAIT"),
            "qualified Linux local process ownership is required")
    require(type(argv) is list and len(argv) == 6 and all(type(a) is str for a in argv)
            and Path(argv[0]).is_absolute() and argv[1] == "-t" and argv[2].isdigit()
            and 0 < int(argv[2]) <= 0x7fffffff and argv[3:5] == ["shell", "-T"]
            and re.fullmatch(r"/data/local/tmp/hia-[A-Za-z0-9_.-]+/owner[.]elf", argv[5]),
            "one existing explicitly selected Android shell-v2 owner is required")
    argv = list(argv)
    require(type(expected_adb_sha256) is str and re.fullmatch(r"[0-9a-f]{64}", expected_adb_sha256),
            "exact selected adb SHA256 required")
    tool = Path(argv[0])
    require(not tool.is_symlink(), "ordinary pinned adb executable required")
    st = tool.stat()
    raw = tool.read_bytes()
    tool_before = (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
            sha256(raw).hexdigest() == expected_adb_sha256, "selected adb bytes differ")
    output = Path(output)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    # Public mutable cases cannot change this invocation's private snapshot.
    require(type(cases) is list, "exact case list required")
    import secrets
    nonce = secrets.token_bytes(32)
    wire = request_bytes(source, obj, final, cases, nonce=nonce)
    fields = REQUEST.unpack_from(wire)
    case_bytes = wire[REQUEST.size + fields[1]:]
    frozen_cases = []
    for index in range(fields[11]):
        row = struct.unpack_from("<7Q", case_bytes, index * 56)
        frozen_cases.append({"arguments": list(row[:fields[9]]), "expected": row[6]})
    require(request_bytes(source, obj, final, frozen_cases, nonce=nonce) == wire,
            "mutable cases changed while taking the original private snapshot")
    identities = source_identity()
    (output / "request.bin").write_bytes(wire)
    start = time.monotonic()
    report = {"schema": "hepta.hia.android-arm64-static-owned-exchange.v1", "status": "HOLD",
        "profile": PROFILE, "target": TARGET, "argv": argv,
        "proof_execution_location": "operator-host Python/Z3",
        "native_execution_location": "explicit Android child",
        "same_child_x86_release_profile": False,
        "owner_wall_seconds": WALL_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
        "proof_timeout_ms": PROOF_TIMEOUT_MS, "request_sha256": sha256(wire).hexdigest(),
        "source_sha256": sha256(source).hexdigest(), "object_sha256": sha256(obj).hexdigest(),
        "final_image_sha256": sha256(final).hexdigest(), "observer_source_before": identities,
        "go_sent": False, "go_write_attempted": False, "go_bytes_written": 0,
        "native_calls": 0, "remote_terminal_observed": False,
        "physical_device_qualified": False, "whole_language_soundness_proved": False,
        "mcp_arm_execution_enabled": False, "serialized_evidence_is_authority": False}
    pipe = None
    try:
        pipe = _Pipes(argv, start + WALL_SECONDS)
        report["local_transport_pid"] = pipe.process.pid
        pipe.supply(wire)
        ready = pipe.frame(READY_MAGIC)
        (output / "ready.raw").write_bytes(ready)
        pipe.await_authorization_boundary()
        authorization = authorize_ready(source, obj, final, frozen_cases, ready,
                                         query_directory=output / "queries", nonce=nonce)
        (output / "fresh-validation.json").write_text(json.dumps(authorization, sort_keys=True, indent=2) + "\n")
        require(source_identity() == identities, "source changed at actual GO boundary")
        require(time.monotonic() < pipe.deadline and pipe.terminal() is None,
                "original live owner budget must remain before GO")
        # This is the sole GO write; no API accepts a retained authorization.
        pipe.await_authorization_boundary()
        authorization_wire = GO + ready
        report["go_write_attempted"] = True
        report["native_calls"] = None
        try:
            pipe.supply(authorization_wire, close=True)
        finally:
            report["go_bytes_written"] = pipe.sent
            report["go_sent"] = pipe.sent == len(authorization_wire)
        done = pipe.frame(DONE_MAGIC)
        (output / "done.raw").write_bytes(done)
        observed = check_done(source, obj, final, frozen_cases, ready, done, nonce=nonce)
        report["returncode"] = pipe.finish()
        report["remote_terminal_observed"] = True
        report["observation"] = observed
        report["native_calls"] = observed["completed_calls"]
        require(source_identity() == identities, "source changed during invocation")
        report["status"] = "ORIGINAL_PROOF_AND_COMPLETE_LOADED_BYTES_OBSERVED"
    except Exception as exc:
        report["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        if pipe is not None:
            # Cleanup cannot depend on successful evidence I/O. In particular,
            # ENOSPC/EDQUOT must not leave our still-held child waiting for GO.
            report["cleanup"] = pipe.close()
            if not report["cleanup"]["leader_reaped"] or report["cleanup"]["error"]:
                report["status"] = "HOLD"
            for name, content in (("remaining.stdout.raw", bytes(pipe.stdout)),
                                  ("stderr.raw", bytes(pipe.stderr))):
                try:
                    (output / name).write_bytes(content)
                except Exception as exc:
                    report["status"] = "HOLD"
                    report.setdefault("evidence_errors", []).append({
                        "path": name, "type": type(exc).__name__, "message": str(exc)})
        try:
            after = tool.stat()
            require(tool_before == (after.st_dev, after.st_ino, after.st_mode, after.st_size,
                                    after.st_mtime_ns, after.st_ctime_ns)
                    and tool.read_bytes() == raw, "transport executable changed")
            report["observer_source_after"] = source_identity()
            require(report["observer_source_after"] == identities, "observer source identity changed")
        except Exception as exc:
            report["status"] = "HOLD"
            report["final_identity_error"] = {"type": type(exc).__name__, "message": str(exc)}
        report["elapsed_seconds"] = time.monotonic() - start
        try:
            with (output / "report.json").open("x") as stream:
                json.dump(report, stream, sort_keys=True, indent=2)
                stream.write("\n")
        except Exception as exc:
            report["status"] = "HOLD"
            report["report_write_error"] = {"type": type(exc).__name__, "message": str(exc)}
    return report
