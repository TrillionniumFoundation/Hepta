"""Explicit native Mac scalar calls, separate from hosted object production.

The finite primitive-v8 object keeps its existing admission and independent
object-model checks. A fresh trusted host harness is linked around that object;
its exact final bytes and actual loaded HIA text are separately checked. The
Darwin guardian owns each disposable call. No pointer or loaded library escapes
into the Python worker. This is not a slot/adoption or installation capability.
Linux execution and hosted-object selections are unchanged.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile
import time

from .clang_capture import run_bounded
from .hia_agent_store import reject
from .hia_arm64_scalar import (TARGET, WIDTHS, _checked_scalar, _RESERVED_EXPORTS,
    _require_hosted_selection, emit_macos_arm64_scalar_object)
from .hia_arm64_object_format import bind_arm64_scalar_object
from .hia_arm64_object_validation import validate_arm64_scalar_object
from .hia_program import verify_program

from .hia_macos_scalar_profile import (MODE, EXECUTION_PROFILE as PROFILE,
    MAX_IMAGE_BYTES, MAX_CASES, MAX_REPETITIONS, MAX_INVOCATIONS,
    MAX_PREPARE_SECONDS, MIN_PROOF_MS, MAX_PROOF_MS, MAX_NATIVE_MS,
    NATIVE_CPU_SECONDS, NATIVE_STACK_BYTES)
_OWNER_ENTRY = "hia_macos_scalar_owner_main"
_USER_ALIAS = "hia_macos_scalar_target"
_BUILD_TOKEN = object()
_HEX16 = re.compile(r"[0-9a-f]{16}\Z")
_RUNTIME_NAMES = frozenset({
    _OWNER_ENTRY, _USER_ALIAS,
    "observe_leaf", "observer_context", "targets", "hia_argument_widths", "expected_text",
    "fail", "loaded", "read_exact", "hex_value", "checked_call",
    "read", "printf", "fprintf", "putchar", "fflush", "ferror", "exit",
    "memcmp", "memcpy", "memset", "setrlimit", "getpid", "getppid",
    "dladdr", "mach_vm_region", "mach_task_self", "mach_task_self_",
    "mach_port_deallocate", "__error", "stdin", "stdout", "stderr",
})

def _require(condition, message):
    if not condition:
        reject("E_HIA_MACOS_EXECUTION", message, "execution")

def _host():
    _require(sys.platform == "darwin" and os.uname().machine == "arm64",
             "the explicit Mac scalar execution profile requires native Darwin arm64")
    _require_hosted_selection()

def _stamp(value):
    return tuple(getattr(value, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
        "st_size", "st_mtime_ns", "st_ctime_ns"))

def _capture(path, limit=MAX_IMAGE_BYTES, *, system_tool=False):
    path = Path(path)
    _require(path.is_absolute() and path.resolve(strict=True) == path,
             "canonical input path required")
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode)
             and (before.st_nlink == 1 or system_tool and before.st_uid == 0)
             and not before.st_mode & 0o022 and 0 < before.st_size <= limit,
             "bounded ordinary input required; artifacts require one link")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    primary = None
    try:
        _require(_stamp(os.fstat(fd)) == _stamp(before), "input changed before capture")
        chunks, total = [], 0
        while True:
            data = os.read(fd, min(1 << 20, limit + 1 - total))
            if not data:
                break
            total += len(data)
            _require(total <= limit, "input grew beyond bound")
            chunks.append(data)
        raw = b"".join(chunks)
        _require(len(raw) == before.st_size and _stamp(os.fstat(fd)) == _stamp(before)
                 and _stamp(path.lstat()) == _stamp(before), "input changed during capture")
        return raw, _stamp(before)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            os.close(fd)
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("input descriptor close: " + repr(error))

def _write(path, raw, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, mode)
    primary = None
    try:
        remaining = memoryview(raw)
        while remaining:
            count = os.write(fd, remaining)
            _require(count > 0, "short owned-file write")
            remaining = remaining[count:]
        os.fsync(fd)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            os.close(fd)
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("owned-file close: " + repr(error))

def _root(value):
    path = Path(value)
    info = path.lstat()
    _require(path.is_absolute() and path.resolve(strict=True) == path
             and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
             and not info.st_mode & 0o022, "private canonical execution scratch parent required")
    return path

@contextmanager
def _workspace(parent, prefix):
    temporary = tempfile.TemporaryDirectory(prefix=prefix, dir=parent)
    primary = None
    try:
        yield Path(temporary.name)
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            temporary.cleanup()
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("private workspace cleanup: " + repr(error))

def bind_macos_scalar_executable(image, object_bytes, export):
    """Bind a real MH_EXECUTE function to the whole independently parsed object."""
    bound = bind_arm64_scalar_object(object_bytes, export, TARGET)
    _require(type(image) is bytes and 32 <= len(image) <= MAX_IMAGE_BYTES,
             "bounded immutable Mach-O executable required")
    h = struct.unpack_from("<8I", image)
    _require(h[0] == 0xfeedfacf and h[1] == 0x0100000c and h[2] == 0 and h[3] == 2
             and 1 <= h[4] <= 64 and h[7] == 0, "native arm64 MH_EXECUTE header required")
    end = 32 + h[5]
    _require(end <= len(image), "complete Mach-O command range required")
    cursor, sections, symbols, main_count, main_offset = 32, [], None, 0, None
    for _ in range(h[4]):
        _require(cursor + 8 <= end, "truncated Mach-O load command")
        command, size = struct.unpack_from("<II", image, cursor)
        _require(size >= 8 and size % 8 == 0 and cursor + size <= end,
                 "invalid Mach-O load-command extent")
        if command == 0x19:
            _require(size >= 72, "complete segment command required")
            seg = struct.unpack_from("<II16sQQQQiiII", image, cursor)
            _require(seg[9] <= 64 and size == 72 + 80 * seg[9]
                     and seg[5] <= len(image) and seg[6] <= len(image) - seg[5],
                     "complete bounded segment sections required")
            for index in range(seg[9]):
                row = struct.unpack_from("<16s16sQQIIIIIIII", image, cursor + 72 + 80*index)
                sections.append((row, seg))
        elif command == 2:
            _require(size == 24 and symbols is None, "one complete symbol table required")
            symbols = struct.unpack_from("<4I", image, cursor + 8)
        elif command == 0x80000028:
            _require(size == 24, "complete LC_MAIN required")
            main_count += 1
            main_offset, _stack_size = struct.unpack_from("<QQ", image, cursor+8)
        cursor += size
    _require(cursor == end and symbols is not None and main_count == 1,
             "complete executable commands and one entrypoint required")
    offset, count, strings_at, strings_size = symbols
    _require(1 <= count <= 65536 and offset <= len(image) - count*16
             and 0 < strings_size <= len(image) and strings_at <= len(image) - strings_size,
             "bounded complete symbol and string tables required")
    strings, matches, owners = image[strings_at:strings_at+strings_size], [], []
    for index in range(count):
        string, typ, section, description, value = struct.unpack_from("<IBBHQ", image, offset + 16*index)
        _require(string < len(strings), "symbol string index outside table")
        stop = strings.find(b"\0", string)
        _require(stop >= string, "unterminated symbol")
        symbol = strings[string:stop]
        if symbol == ("_" + _OWNER_ENTRY).encode("ascii"):
            _require(typ == 0x0f and description in {0, 0x10}
                     and 0 < section <= len(sections), "ordinary host entry symbol required")
            owner_row, owner_segment = sections[section-1]
            owner_start = owner_row[4] + value - owner_row[2]
            _require(owner_row[0].rstrip(b"\0") == b"__text"
                     and owner_row[1].rstrip(b"\0") == b"__TEXT"
                     and owner_segment[2].rstrip(b"\0") == b"__TEXT"
                     and owner_segment[7] == 5 and owner_segment[8] == 5
                     and owner_row[7] == 0 and value % 4 == 0
                     and owner_row[2] <= value < owner_row[2]+owner_row[3]
                     and owner_segment[5] <= owner_start
                     and owner_start+4 <= owner_segment[5]+owner_segment[6]
                     and owner_start+4 <= len(image),
                     "host entry must lie in the bounded immutable executable text")
            owners.append({"symbol": _OWNER_ENTRY, "file_offset": owner_start, "virtual_address": value})
        if symbol != ("_" + export).encode("ascii"):
            continue
        _require(typ == 0x0f and description == 0 and 0 < section <= len(sections),
                 "one ordinary external text definition required")
        row, segment = sections[section-1]
        length = len(bound.text)
        _require(row[0].rstrip(b"\0") == b"__text" and row[1].rstrip(b"\0") == b"__TEXT"
                 and segment[2].rstrip(b"\0") == b"__TEXT"
                 and segment[7] == 5 and segment[8] == 5 and row[7] == 0
                 and row[2] <= value and value - row[2] + length <= row[3],
                 "whole function must lie in a nonwritable executable text segment")
        start = row[4] + value - row[2]
        _require(segment[5] <= start and start + length <= segment[5] + segment[6]
                 and start + length <= len(image), "function file extent escapes executable segment")
        _require(image[start:start+length] == bound.text, "linked function differs from supplied object")
        matches.append({"file_offset": start, "virtual_address": value, "text_bytes": length,
                        "text_sha256": sha256(bound.text).hexdigest(),
                        "segment_initial_protection": segment[8], "segment_max_protection": segment[7]})
    _require(len(matches) == 1, "one exact executable scalar export required")
    _require(len(owners) == 1 and owners[0]["file_offset"] == main_offset,
             "LC_MAIN must select the separate trusted invocation owner")
    return {"schema": "hepta.hia.macos-scalar-final-image.v1", "target": TARGET,
            "artifact_sha256": sha256(image).hexdigest(), "artifact_bytes": len(image),
            "object_binding": bound.binding, "function": matches[0], "host_entry": owners[0],
            "loaded_image_checked": False, "execution_authority_granted": False}

@dataclass(frozen=True, init=False)
class MacOSScalarImage:
    """Opaque result of this process's actual build; not a serialized authority."""
    artifact_bytes: bytes
    object_bytes: bytes
    core_bytes: bytes
    export: str
    parameter_types: tuple
    result_type: str
    evidence_bytes: bytes
    _pid: int = field(repr=False)
    _token: object = field(repr=False)

    def __init__(self, *, _token, artifact_bytes, object_bytes, core_bytes, export,
                 parameter_types, result_type, evidence_bytes):
        _require(_token is _BUILD_TOKEN, "only a completed local Mac build may issue an execution image")
        for name, value in locals().copy().items():
            if name not in {"self", "__class__"}:
                object.__setattr__(self, name, value)
        object.__setattr__(self, "_pid", os.getpid())

    def evidence(self):
        return json.loads(self.evidence_bytes)

    def signatures(self):
        return {self.export: {"params": list(self.parameter_types), "returns": [self.result_type]}}

def _fixture(export, params, result, text):
    types = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t"}
    declaration = ", ".join(types[p] for p in params) or "void"
    return (f'extern {types[result]} {_USER_ALIAS}({declaration}) __asm__("_{export}");\n'
        + "static const unsigned char expected_text[] = {"
        + ",".join(str(byte) for byte in text) + "};\n"
        + f"#define HIA_PARAMETER_COUNT {len(params)}\n#define HIA_RESULT_WIDTH {WIDTHS[result]}\n"
        + "static const unsigned hia_argument_widths[6] = {"
        + ",".join(str(WIDTHS[p]) for p in params) + ("," if params and len(params)<6 else "")
        + ",".join("0" for _ in range(6-len(params))) + "};\n"
        + "static const struct target targets[] = {{(const unsigned char *)(uintptr_t)&"
        + _USER_ALIAS + ", expected_text, sizeof(expected_text), NULL}};\n").encode("ascii")

def prepare_macos_scalar_image(document, *, clang, sdk, scratch_parent, timeout_seconds=MAX_PREPARE_SECONDS):
    """Actual object proof and native link, never an imported producer receipt.

    The independent proof remains object-only. The trusted host harness and
    platform loader remain separate assumptions; invocation checks their final
    file and actual HIA text. This does not publish an Agent generation.
    """
    _host()
    _require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
             and 0 < timeout_seconds <= MAX_PREPARE_SECONDS, "bounded preparation budget required")
    began = time.monotonic()
    deadline = began + timeout_seconds
    parent = _root(scratch_parent)
    clang = Path(clang).resolve(strict=True)
    compiler_before = _capture(clang, 256 << 20, system_tool=True)
    sdk = Path(sdk).resolve(strict=True)
    _require(sdk.is_dir(), "actual explicit macOS SDK directory required")
    checked = verify_program(document)
    _require(not (checked.scalar_entrypoints & _RESERVED_EXPORTS),
             "reserved export is unsupported by the unchanged scalar object proof profile")
    checked, function, _block = _checked_scalar(checked)
    export = function["name"]
    _require(export not in _RUNTIME_NAMES, "export collides with the fixed execution owner")
    emitted = emit_macos_arm64_scalar_object(checked)
    remaining_ms = int((deadline-time.monotonic())*1000)
    _require(remaining_ms >= MIN_PROOF_MS, "insufficient remaining proof budget before solver entry")
    proof = validate_arm64_scalar_object(checked.canonical_bytes, emitted.object_bytes,
        target=TARGET, timeout_ms=min(MAX_PROOF_MS, remaining_ms))
    _require(proof.get("ok") is True and proof.get("status") == "smt_validated_not_executed"
             and proof.get("object_sha256") == sha256(emitted.object_bytes).hexdigest()
             and proof.get("core_sha256") == checked.sha256,
             "the exact supplied object has no completed independent scalar proof")
    params = tuple(p["type"] for p in function["params"])
    result_type = function["returns"][0]
    evidence = {"schema": "hepta.hia.macos-scalar-local-build.v1", "profile": PROFILE,
        "core_sha256": checked.sha256, "object_sha256": sha256(emitted.object_bytes).hexdigest(),
        "proof": proof, "compiler": {"path": str(clang), "bytes": len(compiler_before[0]),
            "sha256": sha256(compiler_before[0]).hexdigest()}, "sdk": str(sdk),
        "scope": {"native_call_performed": False, "agent_adoption_authorized": False,
                  "installed_or_recovery_qualified": False, "whole_isa_proved": False,
                  "host_harness_and_os_loader_trusted": True, "sdk_full_tree_hashed": False}}
    primary = None
    try:
        with _workspace(parent, "hia-macos-build-") as root:
            files = {"program.o": emitted.object_bytes,
                     "program.inc": _fixture(export, params, result_type, emitted.text_bytes),
                     "owner.c": _OWNER_C.encode("ascii"), "owner.S": _OWNER_S.encode("ascii")}
            for name, raw in files.items():
                _write(root/name, raw)
            argv = [str(clang), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-arch", "arm64", "-mmacosx-version-min=13.0", "-isysroot", str(sdk),
                    str(root/"owner.c"), str(root/"owner.S"), str(root/"program.o"),
                    "-Wl,-e,_" + _OWNER_ENTRY, "-o", str(root/"program")]
            remaining = min(30.0, deadline-time.monotonic())
            _require(remaining > 0, "preparation deadline exhausted before native link")
            completed = run_bounded(argv, cwd=root, timeout=remaining, _deadline=deadline,
                stdout_limit=1 << 20, stderr_limit=1 << 20, stdin_limit=0)
            evidence["link"] = {"argv": argv, "returncode": completed.returncode,
                "stdout": completed.stdout, "stderr": completed.stderr,
                "original_seconds": 30}
            _require(completed.returncode == 0, "native macOS link did not complete successfully")
            image, _ = _capture(root/"program")
            for name, raw in files.items():
                _require(_capture(root/name)[0] == raw, "owned build input changed")
            evidence["final_image"] = bind_macos_scalar_executable(image, emitted.object_bytes, export)
            _require(time.monotonic() < deadline, "preparation deadline exhausted")
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            _require(_capture(clang, 256 << 20, system_tool=True) == compiler_before,
                     "selected native compiler changed")
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("compiler closure: " + repr(error))
    evidence["elapsed_seconds"] = time.monotonic() - began
    prepared = MacOSScalarImage(_token=_BUILD_TOKEN, artifact_bytes=image,
        object_bytes=emitted.object_bytes, core_bytes=checked.canonical_bytes,
        export=export, parameter_types=params, result_type=result_type,
        evidence_bytes=json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    _require(time.monotonic() < deadline, "preparation deadline expired during closure")
    return prepared

def _admit(image, artifact_bytes, signatures, cases, warmup, repetitions):
    _require(type(image) is MacOSScalarImage and image._token is _BUILD_TOKEN
             and image._pid == os.getpid(), "fresh current-process Mac build owner required")
    _require(type(artifact_bytes) is bytes and artifact_bytes == image.artifact_bytes,
             "execution bytes differ from actual build")
    _require(type(signatures) is dict and signatures == image.signatures(),
             "supplied ABI differs from the admitted exact scalar function")
    _require(type(cases) is list and 1 <= len(cases) <= MAX_CASES
             and type(warmup) is int and 0 <= warmup <= MAX_REPETITIONS
             and type(repetitions) is int and 1 <= repetitions <= MAX_REPETITIONS
             and len(cases)*(warmup+repetitions) <= MAX_INVOCATIONS, "finite native call budget required")
    frozen = []
    for case in cases:
        _require(type(case) is dict and set(case) == {"function", "arguments"}
                 and case["function"] == image.export and type(case["arguments"]) is list
                 and len(case["arguments"]) == len(image.parameter_types),
                 "case does not match the single scalar ABI")
        arguments = tuple(case["arguments"])
        _require(all(type(value) is int and 0 <= value < 1 << WIDTHS[typ]
                     for value, typ in zip(arguments, image.parameter_types)),
                 "arguments must be exact unsigned values of their declared widths")
        frozen.append(arguments)
    bind_macos_scalar_executable(artifact_bytes, image.object_bytes, image.export)
    return tuple(frozen)

def _request(cases, warmup, repetitions):
    return ("HMAC1\n" + f"{len(cases):08x}{warmup:08x}{repetitions:08x}\n"
            + "".join("".join(f"{x:016x}" for x in (*case, *(0 for _ in range(6-len(case)))))+"\n"
                      for case in cases))

def _report(raw, image, count, warmup, repetitions):
    _require(type(raw) is bytes and raw.endswith(b"\n"), "complete raw native output required")
    lines = raw.decode("ascii").splitlines()
    _require(len(lines) == count+6, "native report has missing or additional records")
    owner = lines[0].split(" ")
    _require(len(owner) == 3 and owner[0] == "owner" and all(x.isdecimal() for x in owner[1:]),
             "native process observation missing")
    _require(int(owner[1]) > 0 and int(owner[2]) > 0, "invalid reported process identity")
    text = bind_arm64_scalar_object(image.object_bytes, image.export, TARGET).text.hex()
    mappings = []
    for index, phase in ((1, "before"), (count+3, "after")):
        row = lines[index].split(" ")
        _require(len(row) == 13 and row[:3] == ["mapping", "0", phase]
                 and all(x.isdecimal() for x in row[3:]), "complete actual mapping record required")
        values = tuple(int(x) for x in row[3:])
        pointer, base, start, size, protection, maximum, shared, inheritance, offset, share_mode = values
        _require(pointer % 4 == 0 and base > 0 and start <= pointer
                 and 0 < len(text)//2 <= size and pointer-start <= size-len(text)//2
                 and protection == 5 and maximum & protection == protection
                 and maximum & ~7 == 0 and shared == 0 and inheritance == 1
                 and 1 <= share_mode <= 8, "native RX mapping or Darwin inheritance differs")
        _require(lines[index+1] == "text 0 " + phase + " " + text,
                 "actual loaded HIA text differs from complete object text")
        mappings.append(values)
    _require(mappings[0] == mappings[1], "actual loaded mapping changed during calls")
    observations = []
    for index in range(count):
        row = lines[3+index].split(" ")
        _require(len(row) == 19 and row[:2] == ["case", str(index)]
                 and all(_HEX16.fullmatch(x) for x in row[2:]),
                 "complete ordered scalar observation required")
        value = int(row[2], 16)
        registers = tuple(int(x, 16) for x in row[3:])
        _require(value == registers[0] and value < 1 << WIDTHS[image.result_type]
                 and registers[1] == registers[2] and registers[1] % 16 == 0
                 and registers[14] == registers[15]
                 and all(registers[r-16] == (0x13579bdf24680000 | r) for r in range(19,30)),
                 "return value, zero extension or saved integer ABI differs")
        observations.append({"case": index, "result": value, "registers": list(registers)})
    _require(lines[-1] == f"complete {count} {warmup} {repetitions}",
             "native completion does not match the complete request")
    return {"schema": "hepta.hia.agent.macos-arm64-scalar-executable-observation.v1",
        "artifact_sha256": sha256(image.artifact_bytes).hexdigest(),
        "reported_native_pid": int(owner[1]), "reported_guardian_pid": int(owner[2]),
        "planned_cases": count, "warmup": warmup, "repetitions": repetitions,
        "complete": True, "mapping_before": list(mappings[0]), "mapping_after": list(mappings[1]),
        "observations": observations, "loaded_hia_text_sha256": sha256(bytes.fromhex(text)).hexdigest(),
        "scope": {"strict_linux_address_space_limit": False, "linux_parent_death_signal": False,
                  "detached_descendant_containment": False, "agent_adoption_authorized": False}}

def run_macos_scalar_batch(artifact_bytes, signatures, cases, *, image, warmup=0,
        repetitions=1, timeout_ms=MAX_NATIVE_MS, memory_bytes=None, foreign_buffer_exports=(),
        capture_buffers=False, scratch_parent=None):
    """An explicit finite native call; Linux resource policy is never relabeled."""
    _host()
    _require(memory_bytes is None, "Darwin does not claim the Linux address-space limit; select None explicitly")
    _require(foreign_buffer_exports == () and capture_buffers is False,
             "the Mac scalar profile has no foreign buffers")
    _require(type(timeout_ms) is int and 0 < timeout_ms <= MAX_NATIVE_MS,
             "Mac native wall budget must be in 1..20000 ms")
    started = time.monotonic_ns()
    deadline = time.monotonic() + timeout_ms/1000
    frozen = _admit(image, artifact_bytes, signatures, cases, warmup, repetitions)
    parent = _root(scratch_parent)
    payload = _request(frozen, warmup, repetitions)
    primary = None
    with _workspace(parent, "hia-macos-call-") as root:
        path = root/"program"
        _write(path, artifact_bytes, 0o500)
        before = _capture(path)
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            _require(_stamp(os.fstat(fd)) == before[1], "owned execution inode changed")
            remaining = deadline-time.monotonic()
            _require(remaining > 0, "native deadline exhausted before launch")
            completed = run_bounded([str(path)], cwd=root, input_text=payload,
                timeout=remaining, _deadline=deadline, stdout_limit=2 << 20,
                stderr_limit=65536, stdin_limit=1 << 20)
            _require(completed.returncode == 0 and completed.raw_stderr == b"",
                     "owned native call did not complete successfully")
            result = _report(completed.raw_stdout, image, len(frozen), warmup, repetitions)
            _require(time.monotonic() < deadline, "native deadline expired before result acceptance")
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                _require(_capture(path) == before and _stamp(os.fstat(fd)) == before[1],
                         "owned executable bytes or inode changed during invocation")
            except BaseException as error:
                if primary is None:
                    primary = error
                else:
                    primary.add_note("execution file closure: " + repr(error))
            try:
                os.close(fd)
            except BaseException as error:
                if primary is None:
                    primary = error
                else:
                    primary.add_note("execution descriptor close: " + repr(error))
            if primary is not None and sys.exception() is None:
                raise primary
    outcome = {"status": "returned", "termination_confirmed": True, "started": True,
        "wall_ns": str(time.monotonic_ns()-started), "returncode": completed.returncode,
        "stdout_sha256": sha256(completed.raw_stdout).hexdigest(),
        "stderr_sha256": sha256(completed.raw_stderr).hexdigest(), "report": result,
        "_execution_process_output": {"stdout": completed.raw_stdout, "stderr": completed.raw_stderr}}
    _require(time.monotonic() < deadline, "native deadline expired during cleanup")
    return outcome

_OWNER_C = "/* Finite scalar observer. HIA instructions come only from prebuilt objects.\n * Darwin mapping/ABI observations adapt this repository's a699bd035ec66bb185f4975e9060b19835649ded\n * tools/aarch64_darwin_observer/observer.c; no original license notice removed.\n * These observations establish this invocation only, not a refinement proof.\n */\n#include <inttypes.h>\n#include <stddef.h>\n#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <sys/resource.h>\n#include <unistd.h>\n#include <errno.h>\n#if defined(__APPLE__) && defined(__aarch64__)\n#include <dlfcn.h>\n#include <mach/mach.h>\n#include <mach/mach_vm.h>\n#include <mach/vm_inherit.h>\n#include <mach/vm_region.h>\n#define MAC_ARM64 1\n#else\n#define MAC_ARM64 0\n#endif\n\nstruct target {\n    const unsigned char *code, *expected;\n    size_t length;\n    uint64_t (*call)(const uint64_t *);\n};\nstruct test_case { size_t target; uint64_t arguments[6], expected; };\nstruct context { uint64_t function, arguments[6], observation[16]; };\nstruct context *observer_context;\n#if MAC_ARM64\nextern void observe_leaf(struct context *);\n#endif\n_Static_assert(offsetof(struct context, observation) == 56, \"assembly observation offset\");\n_Static_assert(sizeof(struct context) == 184, \"assembly complete context\");\n_Static_assert(sizeof(uintptr_t) == 8, \"64-bit native ABI\");\n#include \"program.inc\"\n\nstatic void fail(const char *reason) {\n    fprintf(stderr, \"scalar observer refusal: %s\\n\", reason);\n    exit(74);\n}\n\n#if MAC_ARM64\nstatic void loaded(const struct target *target, size_t index, const char *phase) {\n    uintptr_t pointer = (uintptr_t)target->code;\n    if (!target->length || target->length > UINTPTR_MAX - pointer)\n        fail(\"bounded whole function address range\");\n    mach_vm_address_t start = (mach_vm_address_t)pointer;\n    mach_vm_size_t size = 0;\n    vm_region_basic_info_data_64_t info = {0};\n    mach_msg_type_number_t count = VM_REGION_BASIC_INFO_COUNT_64;\n    mach_port_t object = MACH_PORT_NULL;\n    kern_return_t result = mach_vm_region(mach_task_self(), &start, &size,\n        VM_REGION_BASIC_INFO_64, (vm_region_info_t)&info, &count, &object);\n    if (object != MACH_PORT_NULL\n            && mach_port_deallocate(mach_task_self(), object) != KERN_SUCCESS)\n        fail(\"basic mapping object port release\");\n    if (result != KERN_SUCCESS || count != VM_REGION_BASIC_INFO_COUNT_64\n            || info.protection != (VM_PROT_READ | VM_PROT_EXECUTE)\n            || (info.max_protection & info.protection) != info.protection\n            || (info.max_protection & ~VM_PROT_ALL) != 0\n            || info.shared != FALSE || info.inheritance != VM_INHERIT_COPY\n            || !size || size > UINT64_MAX - start\n            || start > pointer || target->length > size || pointer - start > size - target->length)\n        fail(\"whole function requires an RX nonshared Mach entry with copy inheritance\");\n    /* Darwin's extended share mode describes VM objects/pages. It is retained\n     * separately from the basic entry's shared flag; no physical-page privacy\n     * or equivalence to Linux /proc/maps private mappings is inferred. */\n    mach_vm_address_t extended_start = (mach_vm_address_t)pointer;\n    mach_vm_size_t extended_size = 0;\n    vm_region_extended_info_data_t extended = {0};\n    count = VM_REGION_EXTENDED_INFO_COUNT;\n    object = MACH_PORT_NULL;\n    result = mach_vm_region(mach_task_self(), &extended_start, &extended_size,\n        VM_REGION_EXTENDED_INFO, (vm_region_info_t)&extended, &count, &object);\n    if (object != MACH_PORT_NULL\n            && mach_port_deallocate(mach_task_self(), object) != KERN_SUCCESS)\n        fail(\"extended mapping object port release\");\n    if (result != KERN_SUCCESS || count != VM_REGION_EXTENDED_INFO_COUNT\n            || extended_start != start || extended_size != size\n            || extended.protection != info.protection\n            || extended.share_mode < SM_COW || extended.share_mode > SM_LARGE_PAGE)\n        fail(\"complete matching Darwin extended mapping observation\");\n    Dl_info image;\n    if (!dladdr(target->code, &image) || !image.dli_fbase) fail(\"loaded image identity\");\n    if (!target->length || memcmp(target->code, target->expected, target->length))\n        fail(\"whole actual loaded function differs from emitted bytes\");\n    printf(\"mapping %zu %s %\" PRIuPTR \" %\" PRIuPTR \" %\" PRIu64 \" %\" PRIu64\n           \" %d %d %d %d %\" PRIu64 \" %u\\n\",\n           index, phase, pointer, (uintptr_t)image.dli_fbase, (uint64_t)start, (uint64_t)size,\n           info.protection, info.max_protection, info.shared, info.inheritance,\n           (uint64_t)info.offset, (unsigned int)extended.share_mode);\n    printf(\"text %zu %s \", index, phase);\n    for (size_t byte = 0; byte < target->length; byte++) printf(\"%02x\", target->code[byte]);\n    putchar('\\n');\n}\n#endif\n\n\n#if !MAC_ARM64\n#error \"This explicit execution profile requires native Darwin arm64\"\n#endif\nstatic void read_exact(unsigned char *data, size_t length) {\n    while (length) {\n        ssize_t count = read(STDIN_FILENO, data, length);\n        if (count < 0 && errno == EINTR) continue;\n        if (count <= 0) fail(\"complete bounded invocation frame\");\n        data += (size_t)count; length -= (size_t)count;\n    }\n}\nstatic uint64_t hex_value(const unsigned char *data, size_t length) {\n    uint64_t value = 0;\n    for (size_t i = 0; i < length; i++) {\n        unsigned digit = data[i] >= '0' && data[i] <= '9' ? data[i] - '0' :\n            data[i] >= 'a' && data[i] <= 'f' ? data[i] - 'a' + 10 : 16;\n        if (digit == 16) fail(\"canonical lowercase hexadecimal invocation\");\n        value = (value << 4) | digit;\n    }\n    return value;\n}\nstatic void checked_call(const uint64_t *arguments, struct context *context) {\n    memset(context, 0, sizeof(*context));\n    context->function = (uint64_t)(uintptr_t)targets[0].code;\n    memcpy(context->arguments, arguments, sizeof(context->arguments));\n    observe_leaf(context);\n    if (context->observation[1] != context->observation[2]\n            || context->observation[1] % 16\n            || context->observation[14] != context->observation[15]) fail(\"SP/x18 ABI\");\n    for (size_t i = 19; i <= 29; i++)\n        if (context->observation[i-16] != (UINT64_C(0x13579bdf24680000) | i))\n            fail(\"callee-saved ABI\");\n    if (context->observation[0] > (UINT64_MAX >> (64-HIA_RESULT_WIDTH)))\n        fail(\"zero-extended result width\");\n}\nint hia_macos_scalar_owner_main(void) {\n    struct rlimit cpu = {@CPU@, @CPU@}, stack = {@STACK@, @STACK@}, core = {0, 0};\n    if (setrlimit(RLIMIT_CPU, &cpu) || setrlimit(RLIMIT_STACK, &stack)\n            || setrlimit(RLIMIT_CORE, &core)) fail(\"finite process resource limits\");\n    unsigned char magic[6], header[25], record[97], extra;\n    uint64_t arguments[@CASES@][6];\n    read_exact(magic, sizeof(magic));\n    if (memcmp(magic, \"HMAC1\\n\", sizeof(magic))) fail(\"invocation protocol\");\n    read_exact(header, sizeof(header));\n    if (header[24] != '\\n') fail(\"invocation header terminator\");\n    size_t count = (size_t)hex_value(header, 8);\n    size_t warmup = (size_t)hex_value(header + 8, 8);\n    size_t repetitions = (size_t)hex_value(header + 16, 8);\n    if (!count || count > @CASES@ || warmup > @REPS@ || !repetitions || repetitions > @REPS@\n            || count * (warmup + repetitions) > @CALLS@) fail(\"finite invocation budget\");\n    for (size_t i = 0; i < count; i++) {\n        read_exact(record, sizeof(record));\n        if (record[96] != '\\n') fail(\"invocation record terminator\");\n        for (size_t j = 0; j < 6; j++) {\n            arguments[i][j] = hex_value(record + 16*j, 16);\n            if (j >= HIA_PARAMETER_COUNT) {\n                if (arguments[i][j]) fail(\"unused argument register\");\n            } else if (hia_argument_widths[j] < 64\n                    && arguments[i][j] >> hia_argument_widths[j]) fail(\"argument width\");\n        }\n    }\n    ssize_t trailing;\n    do { trailing = read(STDIN_FILENO, &extra, 1); } while (trailing < 0 && errno == EINTR);\n    if (trailing != 0) fail(\"invocation frame must end exactly\");\n    printf(\"owner %ld %ld\\n\", (long)getpid(), (long)getppid());\n    loaded(&targets[0], 0, \"before\");\n    for (size_t i = 0; i < count; i++) {\n        struct context context = {0};\n        for (size_t j = 0; j < warmup; j++) checked_call(arguments[i], &context);\n        uint64_t value = 0;\n        for (size_t j = 0; j < repetitions; j++) {\n            checked_call(arguments[i], &context);\n            if (j && value != context.observation[0]) fail(\"pure scalar repeated result\");\n            value = context.observation[0];\n        }\n        printf(\"case %zu %016\" PRIx64, i, value);\n        for (size_t j = 0; j < 16; j++) printf(\" %016\" PRIx64, context.observation[j]);\n        putchar('\\n');\n    }\n    loaded(&targets[0], 0, \"after\");\n    printf(\"complete %zu %zu %zu\\n\", count, warmup, repetitions);\n    if (fflush(stdout) || ferror(stdout) || ferror(stderr)) fail(\"complete observation output\");\n    return 0;\n}\n"
_OWNER_S = "// Same-repository original observer body, a699bd035ec66bb185f4975e9060b19835649ded,\n// blob 206f32fb2f4ed535eb234fd434b6d54a82474395. No license notice removed.\n// Independent Darwin AAPCS64 observer. x18 is read, never assigned.\n.section __TEXT,__text,regular,pure_instructions\n.p2align 2\n.globl _observe_leaf\n_observe_leaf:\n    sub sp, sp, #96\n    stp x19, x20, [sp, #0]\n    stp x21, x22, [sp, #16]\n    stp x23, x24, [sp, #32]\n    stp x25, x26, [sp, #48]\n    stp x27, x28, [sp, #64]\n    stp x29, x30, [sp, #80]\n    adrp x9, _observer_context@PAGE\n    str x0, [x9, _observer_context@PAGEOFF]\n    mov x10, sp\n    str x10, [x0, #64]\n    str x18, [x0, #168]\n    mov x9, x0\n.macro sentinel reg, low\n    movz \\reg, #\\low\n    movk \\reg, #0x2468, lsl #16\n    movk \\reg, #0x9bdf, lsl #32\n    movk \\reg, #0x1357, lsl #48\n.endmacro\n    sentinel x19, 19\n    sentinel x20, 20\n    sentinel x21, 21\n    sentinel x22, 22\n    sentinel x23, 23\n    sentinel x24, 24\n    sentinel x25, 25\n    sentinel x26, 26\n    sentinel x27, 27\n    sentinel x28, 28\n    sentinel x29, 29\n    ldr x16, [x9, #0]\n    ldp x0, x1, [x9, #8]\n    ldp x2, x3, [x9, #24]\n    ldp x4, x5, [x9, #40]\n    blr x16\n    adrp x9, _observer_context@PAGE\n    ldr x9, [x9, _observer_context@PAGEOFF]\n    str x0, [x9, #56]\n    mov x10, sp\n    str x10, [x9, #72]\n    stp x19, x20, [x9, #80]\n    stp x21, x22, [x9, #96]\n    stp x23, x24, [x9, #112]\n    stp x25, x26, [x9, #128]\n    stp x27, x28, [x9, #144]\n    str x29, [x9, #160]\n    str x18, [x9, #176]\n    ldr x10, [x9, #64]\n    mov sp, x10\n    ldp x19, x20, [sp, #0]\n    ldp x21, x22, [sp, #16]\n    ldp x23, x24, [sp, #32]\n    ldp x25, x26, [sp, #48]\n    ldp x27, x28, [sp, #64]\n    ldp x29, x30, [sp, #80]\n    add sp, sp, #96\n    ret\n"

# The trusted host wrapper consumes the same declared process limits.
for _key, _value in (("@CPU@", NATIVE_CPU_SECONDS), ("@STACK@", NATIVE_STACK_BYTES),
                     ("@CASES@", MAX_CASES), ("@REPS@", MAX_REPETITIONS),
                     ("@CALLS@", MAX_INVOCATIONS)):
    _OWNER_C = _OWNER_C.replace(_key, str(_value))
del _key, _value
