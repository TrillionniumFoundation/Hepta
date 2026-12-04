"""Frozen same-package kernel profile and physical package readback.

This module constructs plans and checks bytes. It never compiles, runs a
kernel, imports a producer, calls a model, or grants study/ParentAdmission.
A serialized inventory is descriptive and cannot recreate PackageReadback.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
import stat
import struct
import time

SCHEMA = "hepta.hia.kernel-package-profile.v1"
SOURCE_HEAD = "2a03549ad6e9a6bf616a182b3888d10bdb2e134b"
SOURCE_TREE = "b18e30cf14f211b24b94ae4122ca40c3ac5132d8"
PACKAGE_SHA256 = "379b6828bbd73513ad420a99e108cb75ab9eb578d4611f6cd1a7a3a3dbd19bc0"
PACKAGE_BYTES = 314617743
PACKAGE_MEMBERS = 369
COLLECTION_LIMIT = 1073872896
COLLECTION_MANIFEST_LIMIT = 131072
COLLECTION_VOLUME_LIMIT = 268435456
PARSER_SOURCE_GIT_BLOB = "acca0dc919208eb241fd03a9553017d3d3fdb4b6"
PARSER_SOURCE_SHA256 = "68ede1fa324a3ef427e091fdda35cf907afd8f2be9c3ae670644b8baee4a0d66"
OLD_PROTOCOL_SHA256 = "08e0cfb3c5790120ad24dc22fe93e9426fe22a6432b4637bf1673da043b6be1f"
OLD_RUNNER_SHA256 = "261fc80917b1fe109b1b424150806705b9e27c7f54eb1d1be19e331dfbd244b7"
OLD_DRIVER_SHA256 = "d3a19775fe32845e3cd2eeaee52a8346415835d4adb796b06ac8fe99006a6626"
LENGTHS = (0, 1, 7, 15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129,
           255, 256, 257, 4095, 4096, 4097, 65535, 65536)
SAMPLES = 21
WARMUPS = 3
SCALAR_CALLS = 10000000
COMMAND_SECONDS = 120
CLEANUP_SECONDS = 3
NATIVE_PROOF_MILLISECONDS = 10000
READBACK_MAX_NS = 60000000000
REQUIRED_MEMBERS = ("hia", "hia-build-object", "hia-safe-core-prove")
_NO_AUTHORITY = (
    "package bytes do not grant ParentAdmission",
    "no provider or private-maintenance-task authority",
    "no original process, compiler execution, loaded image, or proof is implied",
    "no exclusive CPU or descendant-closure authority",
    "no exact complete economic cost",
)
_TOKEN = object()


class ProfileError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise ProfileError(message)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _integer(value, low, high, name):
    require(type(value) is int and low <= value <= high, name + " out of domain")
    return value


# Verbatim data-only parser from the exact 2a source above. It independently
# reconciles every manifest row with the complete, hashed legacy volume bytes.
def collection_members(raw, expected_sha256):
    """Independently read back every HIASET01 byte and its native receipt digest."""
    def require(condition, message):
        if not condition:
            raise ValueError("release collection " + message)
    require(type(raw) is bytes and 64 <= len(raw) <= COLLECTION_LIMIT,
            "complete extent differs")
    require(type(expected_sha256) is str
            and re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is not None
            and sha256(raw).hexdigest() == expected_sha256,
            "whole-source digest differs from the native receipt")
    magic, version, volumes, count, manifest_bytes, total_bytes, payload_bytes, reserved = (
        struct.unpack_from("<8s7Q", raw))
    require(magic == b"HIASET01" and version == 1 and reserved == 0,
            "header identity differs")
    require(1 <= volumes <= 4 and 1 <= count <= 384,
            "volume or member domain differs")
    require(total_bytes == len(raw)
            and 64 + volumes * 64 + count * 73 <= manifest_bytes
            <= min(COLLECTION_MANIFEST_LIMIT, len(raw)), "manifest extent differs")
    view = memoryview(raw)
    actual, volume_rows = [], []
    next_volume, total_payload, previous = manifest_bytes, 0, b""
    for number in range(volumes):
        descriptor = 64 + number * 64
        start, size, first, files = struct.unpack_from("<4Q", raw, descriptor)
        declared_digest = raw[descriptor + 32:descriptor + 64]
        require(start == next_volume and first == len(actual)
                and 24 <= size <= COLLECTION_VOLUME_LIMIT
                and size <= len(raw) - start, "volume partition differs")
        end = start + size
        require(sha256(view[start:end]).digest() == declared_digest,
                "volume digest differs")
        old_magic, old_count, old_reserved = struct.unpack_from("<8s2Q", raw, start)
        require(1 <= old_count <= 384 and old_reserved == 0 and files == old_count
                and old_count <= count - len(actual), "legacy volume member domain differs")
        expected_magic = (b"HIAREL01" if old_count <= 256 and size <= 134217728
                          else b"HIAREL02")
        require(old_magic == expected_magic, "legacy volume magic is not canonical")
        cursor = start + 24
        for unused in range(old_count):
            require(cursor <= end and end - cursor >= 24, "legacy member header is truncated")
            length, mode, extent = struct.unpack_from("<3Q", raw, cursor)
            cursor += 24
            require(1 <= length <= 127 and mode in (0o400, 0o500)
                    and length <= end - cursor, "legacy member name or mode differs")
            name = raw[cursor:cursor + length]
            require(re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*", name) is not None
                    and name > previous, "global member ordering or name differs")
            cursor += length
            require(extent <= end - cursor, "legacy member payload is truncated")
            digest = sha256(view[cursor:cursor + extent]).digest()
            actual.append((name, mode, extent, number, cursor - start, digest, cursor))
            total_payload += extent
            previous, cursor = name, cursor + extent
        require(cursor == end, "legacy volume has unclaimed trailing bytes")
        volume_rows.append(dict(offset=start, bytes=size, first_member=first,
                                files=files, sha256=declared_digest.hex()))
        next_volume = end
    require(next_volume == len(raw) and len(actual) == count
            and total_payload == payload_bytes, "complete payload coverage differs")
    cursor, members = 64 + volumes * 64, {}
    for name, mode, extent, number, relative, digest, absolute in actual:
        require(cursor <= manifest_bytes and manifest_bytes - cursor >= 72,
                "manifest member header is truncated")
        declared = struct.unpack_from("<5Q", raw, cursor)
        require(declared == (len(name), mode, extent, number, relative),
                "manifest member and legacy volume differ")
        require(raw[cursor + 40:cursor + 72] == digest, "member digest differs")
        require(len(name) <= manifest_bytes - cursor - 72
                and raw[cursor + 72:cursor + 72 + len(name)] == name,
                "manifest member name differs")
        members[name.decode("ascii")] = dict(
            mode=mode, offset=absolute, bytes=extent, sha256=digest.hex())
        cursor += 72 + len(name)
    require(cursor == manifest_bytes, "manifest has unclaimed trailing bytes")
    return members, dict(volumes=volumes, members=count, manifest_bytes=manifest_bytes,
                         payload_bytes=payload_bytes, volume_rows=volume_rows)



def span_calls(length):
    require(type(length) is int and length in LENGTHS, "unregistered length")
    return 100000 if length <= 257 else 10000 if length <= 4097 else 1000


def legacy_inventory():
    rows = [("scalar", arm, 0) for arm in ("scalar-direct", "scalar-verified", "c", "rust")]
    for mode in ("sum", "zero", "copy"):
        for length in LENGTHS:
            arms = ["verified-sse2-64", "verified-sse2-16",
                    "verified-avx2-128", "verified-avx512-256"]
            if mode == "copy":
                arms += ["verified-avx2-copy-byte-tail", "verified-avx512-copy-byte-tail"]
            arms += ["verified-" + isa + ("-copy-endpoints-fast" if mode == "copy" else "-bounded-tail")
                     for isa in ("avx2", "avx512")]
            if mode != "copy":
                arms += ["verified-avx2-bounded-one", "verified-avx512-bounded-one"]
            rows += [(mode, arm, length) for arm in arms + ["direct-packed-u32", "c", "rust"]]
    require(len(rows) == len(set(rows)) == 763, "fixed legacy inventory differs")
    return rows


def _case(mode, arm, length, phase, layout=None, gap=None, address_order=None):
    return {
        "key": [phase, mode, arm, length, layout],
        "phase": phase, "mode": mode, "arm": arm, "length": length,
        "layout": layout, "gap": gap, "address_order": address_order,
        "calls_per_batch": SCALAR_CALLS if mode == "scalar" else span_calls(length),
        "warmup_batches": WARMUPS, "samples_per_case": SAMPLES,
    }


def inventory():
    """Keep all 2,281 old keys, plus a separate declared 208-row C++ domain.

    Old phase order and its two original shuffles remain byte-for-byte
    reproducible. C++ rows are interleaved by the frozen procedure below;
    deleting added rows recovers the original order exactly.
    """
    old = legacy_inventory()
    random.Random(20261119).shuffle(old)
    legacy = [_case(*row, "legacy-v6") for row in old]
    controlled = []
    for mode, arm, length in legacy_inventory():
        if mode == "scalar":
            continue
        layouts = [(131072, "src-low")]
        if mode == "copy":
            layouts = [(gap, order) for gap in (131072, 131136)
                       for order in ("src-low", "src-high")]
        for gap, order in layouts:
            layout = "phase0-reduction" if mode != "copy" else f"phase0-gap{gap}-{order}"
            controlled.append(_case(mode, arm, length, "controlled-layout", layout, gap, order))
    random.Random(20261119).shuffle(controlled)
    require(len(controlled) == 1518, "fixed controlled inventory differs")
    phases = []
    for phase_rows, seed in ((legacy, 2026120401), (controlled, 2026120402)):
        cpp = [dict(deepcopy(row), arm="cpp", key=[row["phase"], row["mode"], "cpp",
                                                row["length"], row["layout"]])
               for row in phase_rows if row["arm"] == "rust"]
        # A random merge preserves each original phase's complete relative
        # order; the separately frozen C++ order is also deterministic.
        random.Random(seed).shuffle(cpp)
        generator = random.Random(seed + 100)
        merged, old_at, cpp_at = [], 0, 0
        while old_at < len(phase_rows) or cpp_at < len(cpp):
            remaining_old = len(phase_rows) - old_at
            remaining_cpp = len(cpp) - cpp_at
            if generator.randrange(remaining_old + remaining_cpp) < remaining_cpp:
                merged.append(cpp[cpp_at])
                cpp_at += 1
            else:
                merged.append(phase_rows[old_at])
                old_at += 1
        phases.extend(merged)
    require(len(phases) == 2489 and len({tuple(row["key"]) for row in phases}) == 2489,
            "complete same-package inventory differs")
    return phases


def native_route(mode, arm):
    """A source-established route, never evidence that a native call ran.

    The packed-u32 foreign wrapper is deliberately unbound here: the normal
    public CLI has no foreign-export extent option. A different internal
    Worker plan is not invented to claim the old wrapper.
    """
    require(mode in ("scalar", "sum", "zero", "copy"), "unknown workload")
    if arm in ("c", "cpp", "rust"):
        return {"producer": arm, "available_in_source": True, "isa": "native",
                "profile": "original-valid-input-reference"}
    if mode == "scalar":
        if arm == "scalar-direct":
            return {"producer": "installed-hia", "available_in_source": True,
                    "backend": "native", "isa": None, "profile": "ordinary-scalar"}
        if arm == "scalar-verified":
            return {"producer": "installed-hia", "available_in_source": True,
                    "backend": "auto", "isa": "native", "profile": "verified-register"}
        raise ProfileError("unknown scalar arm")
    if arm == "verified-sse2-64":
        return {"producer": "installed-hia", "available_in_source": True,
                "backend": "auto", "isa": "sse2", "unroll": 4,
                "profile": "sse2-four-vector-byte-tail"}
    for isa in ("avx2", "avx512"):
        expected = "verified-" + isa + ("-copy-endpoints-fast" if mode == "copy" else "-bounded-tail")
        if arm == expected:
            return {"producer": "installed-hia", "available_in_source": True,
                    "backend": "auto", "isa": isa, "unroll": 4,
                    "profile": "endpoints-fast" if mode == "copy" else "bounded-tail"}
    known = {row[1] for row in legacy_inventory() if row[0] == mode}
    require(arm in known, "unregistered native arm")
    reason = ("public CLI has no admitted packed-u32 foreign-extent route"
              if arm == "direct-packed-u32" else
              "2a native SIMD request has no explicit unroll/tail selector")
    return {"producer": "installed-hia", "available_in_source": False,
            "status": "UNSUPPORTED_NATIVE_PROFILE", "reason": reason}


def _absolute(raw, name):
    require((type(raw) is str or isinstance(raw, Path)) and str(raw) and "\0" not in str(raw), name + " path required")
    path = Path(raw)
    require(path.is_absolute() and ".." not in path.parts and "." not in path.parts,
            name + " must be an absolute nontraversing path")
    return path


def command_for(case, *, source, output, package=None, compiler=None):
    """Create a shell-free command; never execute or accept a JSON package.

    The caller must recheck all captured bytes around the real owned call.
    These arguments alone are not an execution receipt.
    """
    require(type(case) is dict and case in inventory(), "case is not in the fixed inventory")
    source, output = _absolute(source, "source"), _absolute(output, "output")
    require(source != output, "source and output must differ")
    route = native_route(case["mode"], case["arm"])
    require(route["available_in_source"], route.get("reason", "unsupported route"))
    if route["producer"] == "installed-hia":
        require(type(package) is PackageReadback, "actual physical PackageReadback required")
        package._assert_live()
        command = [str(package.member_path("hia")), "build", str(source), "-o", str(output),
                   "--backend", route["backend"], "--kind", "shared"]
        if route["isa"] is not None:
            command += ["--target-isa", route["isa"]]
        return command
    compiler = _absolute(compiler, "compiler")
    if route["producer"] == "rust":
        return [str(compiler), "--crate-type", "cdylib", "--edition=2021",
                "-C", "opt-level=3", "-C", "target-cpu=native", "-C", "panic=abort",
                str(source), "-o", str(output)]
    flags = ["-O3", "-march=native", "-fPIC", "-shared"]
    if route["producer"] == "cpp":
        flags += ["-std=c++17"]
    return [str(compiler), *flags, str(source), "-o", str(output)]


def initial_report():
    rows = []
    for case in inventory():
        route = native_route(case["mode"], case["arm"])
        rows.append({**deepcopy(case), "route": route,
                     "status": "NOT_ATTEMPTED" if route["available_in_source"]
                               else "UNSUPPORTED_NATIVE_PROFILE",
                     "attempt": None, "samples": [], "costs": None})
    return {
        "schema": SCHEMA, "status": "UNSETTLED", "complete": False,
        "source": {"head": SOURCE_HEAD, "tree": SOURCE_TREE},
        "package": {"sha256": PACKAGE_SHA256, "bytes": PACKAGE_BYTES, "members": PACKAGE_MEMBERS},
        "cases": rows, "denominator": 2489, "original_case_denominator": 2281,
        "cpp_added_denominator": 208, "expected_samples": 2489 * 21,
        "primary_comparison_domain": None, "model_cost": None, "preparation_cost": None,
        "measurement_cost": None, "verification_cost": None, "deployment_cost": None,
        "observer_cost": None, "complete_economic_cost": None,
        "no_authority": list(_NO_AUTHORITY),
        "missing_obligations": [
            "actual complete package and installed-member physical readback",
            "frozen original request and all tool/frontend/runtime identities",
            "highest common ISA determined before any timed case",
            "actual native compilation and independent supplied-image proof",
            "complete original command outputs, samples, owner terminal and cleanup",
            "unsupported profiles remain in denominator and prevent complete matrix admission",
            "original outer caller terminal and complete nonoverlapping cost coverage",
        ],
    }


def highest_common_isa(cpuid_rows, affinity):
    """Pure interpretation of original CPUID/XCR0 values; no CPU authority.

    Same rules as the native object producer's host_target. A caller may
    project recorded values with this helper, but a dict cannot mint CPU,
    package, loaded-image, process, study or timing authority.
    """
    require(type(affinity) is list and len(affinity) == 1,
            "one predeclared affinity CPU required")
    require(type(cpuid_rows) is list and len(cpuid_rows) == 1, "complete single-CPU observation required")
    cpu = _integer(affinity[0], 0, 1048575, "CPU")
    row = cpuid_rows[0]
    require(type(row) is dict and set(row) == {"cpu", "max_leaf", "ecx", "xcr0", "ebx"}
            and row["cpu"] == cpu and type(row["cpu"]) is int, "CPU observation domain differs")
    max_leaf = _integer(row["max_leaf"], 0, 4294967295, "CPUID max leaf")
    ecx = _integer(row["ecx"], 0, 4294967295, "CPUID leaf1 ECX")
    ebx = _integer(row["ebx"], 0, 4294967295, "CPUID leaf7 EBX")
    xcr0 = _integer(row["xcr0"], 0, (1 << 64) - 1, "XCR0")
    if max_leaf < 7 or ecx & 469762048 != 469762048 or xcr0 & 6 != 6 or ebx & 32 == 0:
        return "sse2"
    if xcr0 & 230 != 230 or ebx & 1073807360 != 1073807360:
        return "avx2"
    return "avx512"


def primary_keys(isa):
    """Freeze candidate selection by CPU facts, never by observed timings."""
    require(isa in ("sse2", "avx2", "avx512"), "unregistered highest ISA")
    chosen = []
    for row in inventory():
        if row["mode"] == "scalar":
            eligible = row["arm"] == "scalar-verified"
        else:
            arm = ("verified-sse2-64" if isa == "sse2" else
                   "verified-" + isa + ("-copy-endpoints-fast" if row["mode"] == "copy" else "-bounded-tail"))
            eligible = row["arm"] == arm
        if eligible:
            chosen.append(deepcopy(row["key"]))
    require(len(chosen) == 208, "predeclared primary domain differs")
    return chosen


def _signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _directory_signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def _deadline(deadline_ns):
    now = time.monotonic_ns()
    _integer(deadline_ns, now + 1, now + READBACK_MAX_NS, "read-only deadline")


def _remaining(deadline_ns):
    require(time.monotonic_ns() < deadline_ns, "read-only deadline expired")


@dataclass
class _Captured:
    path: Path
    fd: int
    physical: tuple
    bytes: int
    sha256: str


class _Physical:
    def __init__(self):
        self.files = {}
        self.directories = {}
        self.operations = []
        self.failed = False
        self.closed = False

    def _directory(self, path, deadline_ns):
        _remaining(deadline_ns)
        require(path.is_absolute(), "absolute directory required")
        if str(path) in self.directories:
            return self.directories[str(path)][0]
        if path == Path("/"):
            fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        else:
            parent = self._directory(path.parent, deadline_ns)
            fd = os.open(path.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                         dir_fd=parent)
        info = os.fstat(fd)
        require(stat.S_ISDIR(info.st_mode), "ordinary directory required")
        self.directories[str(path)] = (fd, _directory_signature(info))
        return fd

    def capture(self, path, maximum, deadline_ns, *, expected=None, mode=None, retain=False):
        _remaining(deadline_ns)
        path = _absolute(path, "physical")
        key = str(path)
        require(key not in self.files, "duplicate original physical path")
        parent = self._directory(path.parent, deadline_ns)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
        try:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_uid in (0, os.getuid())
                    and not info.st_mode & 0o022 and 0 <= info.st_size <= maximum,
                    "bounded owner-controlled ordinary file required")
            if mode is not None:
                require(stat.S_IMODE(info.st_mode) == mode, "installed member mode differs")
            data, digest = self._read(fd, info.st_size, deadline_ns, retain)
            require(_signature(os.fstat(fd)) == _signature(info)
                    == _signature(os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                    "file changed during complete read")
            if expected is not None:
                require(expected == {"bytes": info.st_size, "sha256": digest}, "complete file bytes differ")
            self.files[key] = _Captured(path, fd, _signature(info), info.st_size, digest)
            return data
        except BaseException:
            os.close(fd)
            raise

    @staticmethod
    def _read(fd, size, deadline_ns, retain):
        if retain:
            # One bounded ordinary-file read retains a single immutable copy.
            # A short read is unresolved; it cannot be padded or called EOF.
            # The full digest and terminal physical checks still happen before
            # this readback grants byte custody. No business allowance renews.
            _remaining(deadline_ns)
            raw = os.pread(fd, size, 0)
            require(len(raw) == size, "incomplete retained physical read")
            require(os.pread(fd, 1, size) == b"", "unclaimed trailing physical bytes")
            digest = sha256(raw).hexdigest()
            _remaining(deadline_ns)
            return raw, digest
        digest, position = sha256(), 0
        while position < size:
            _remaining(deadline_ns)
            block = os.pread(fd, min(1048576, size - position), position)
            require(bool(block), "premature physical EOF")
            position += len(block)
            digest.update(block)
        require(os.pread(fd, 1, position) == b"", "unclaimed trailing physical bytes")
        _remaining(deadline_ns)
        return None, digest.hexdigest()

    def check(self, deadline_ns):
        require(not self.failed and not self.closed, "physical capability is closed or sticky-refused")
        started = time.monotonic_ns()
        complete = False
        try:
            _deadline(deadline_ns)
            for path, (fd, observed) in self.directories.items():
                _remaining(deadline_ns)
                if path == "/":
                    current = os.stat("/", follow_symlinks=False)
                else:
                    parent = self.directories[str(Path(path).parent)][0]
                    current = os.stat(Path(path).name, dir_fd=parent, follow_symlinks=False)
                require(_directory_signature(current) == observed ==
                        _directory_signature(os.fstat(fd)), "original directory was replaced")
            for file in self.files.values():
                _remaining(deadline_ns)
                parent = self.directories[str(file.path.parent)][0]
                require(_signature(os.fstat(file.fd)) == file.physical ==
                        _signature(os.stat(file.path.name, dir_fd=parent, follow_symlinks=False)),
                        "original file physical identity changed")
                unused, digest = self._read(file.fd, file.bytes, deadline_ns, False)
                require(digest == file.sha256 and _signature(os.fstat(file.fd)) == file.physical ==
                        _signature(os.stat(file.path.name, dir_fd=parent, follow_symlinks=False)),
                        "original complete bytes changed")
            complete = True
        except BaseException:
            self.failed = True
            raise
        finally:
            self.operations.append({"operation": "complete_original_file_reread",
                                    "start_ns": started, "end_ns": time.monotonic_ns(),
                                    "complete": complete, "scope": "read-only, no renewed business allowance"})

    def close(self):
        if not self.closed:
            for file in self.files.values():
                os.close(file.fd)
            for fd, unused in self.directories.values():
                os.close(fd)
            self.closed = True


def _depot_inventory(physical, depot, members, original, deadline_ns):
    """Check the exact original directory and every anchored ancestor."""
    _remaining(deadline_ns)
    require(type(physical) is _Physical and not physical.closed and not physical.failed,
            "original depot byte custody is closed or sticky-refused")
    cursor = depot
    while True:
        _remaining(deadline_ns)
        key = str(cursor)
        require(key in physical.directories, "original depot directory anchor missing")
        fd, signature = physical.directories[key]
        if cursor == Path("/"):
            current = os.stat("/", follow_symlinks=False)
        else:
            parent = physical.directories.get(str(cursor.parent))
            require(parent is not None, "original depot ancestor missing")
            current = os.stat(cursor.name, dir_fd=parent[0], follow_symlinks=False)
        require(_directory_signature(os.fstat(fd)) == signature == _directory_signature(current),
                "original depot ancestor identity changed")
        if cursor == depot:
            require(_signature(os.fstat(fd)) == original == _signature(current),
                    "original complete depot directory identity changed")
            require(sorted(os.listdir(fd)) == sorted(members), "exact original depot member names changed")
            require(_signature(os.fstat(fd)) == original, "depot changed during complete inventory read")
        if cursor == Path("/"):
            break
        cursor = cursor.parent
    _remaining(deadline_ns)


class PackageReadback:
    __slots__ = ("_physical", "_members", "_depot", "_binding", "_depot_physical")

    def __init__(self, token, physical, members, depot, binding, depot_physical=None):
        require(token is _TOKEN and type(physical) is _Physical, "use actual read_package")
        self._physical, self._members, self._depot = physical, deepcopy(members), depot
        require(type(depot_physical) is tuple and len(depot_physical) == 9, "original full depot identity required")
        self._binding = deepcopy(binding)
        self._depot_physical = depot_physical

    def _assert_live(self):
        require(not self._physical.failed and not self._physical.closed,
                "package capability is closed or sticky-refused")

    @property
    def binding(self):
        self._assert_live()
        return deepcopy(self._binding)

    @property
    def members(self):
        self._assert_live()
        return deepcopy(self._members)

    @property
    def costs(self):
        return {"read_only_operations": deepcopy(self._physical.operations),
                "complete_economic_cost": None,
                "caller_final_serialization_and_terminal_not_included": True}

    def member_path(self, name):
        self._assert_live()
        require(type(name) is str and name in self._members, "member not physically captured")
        return self._depot / name

    def check_files(self, *, deadline_ns):
        self._assert_live()
        started, complete = time.monotonic_ns(), False
        try:
            _deadline(deadline_ns)
            _depot_inventory(self._physical, self._depot, self._members,
                             self._depot_physical, deadline_ns)
            self._physical.check(deadline_ns)
            _depot_inventory(self._physical, self._depot, self._members,
                             self._depot_physical, deadline_ns)
            complete = True
        except BaseException:
            self._physical.failed = True
            raise
        finally:
            self._physical.operations.append({
                "operation": "complete_original_depot_inventory_and_members",
                "start_ns": started, "end_ns": time.monotonic_ns(), "complete": complete,
                "scope": "read-only, no renewed business allowance"})

    def close(self):
        self._physical.close()

    def __reduce__(self):
        raise TypeError("physical package capabilities cannot be serialized")


def read_package(package_path, depot_path, *, deadline_ns):
    """Completely read the frozen original package and all actual depot files.

    This capability proves only this readback's physical byte custody. It
    cannot certify the historic native chain, a study parent, future compiler
    execution, proof, CPU observation, sample, process cleanup, or whole cost.
    """
    _deadline(deadline_ns)
    started = time.monotonic_ns()
    physical = _Physical()
    complete = False
    try:
        package = _absolute(package_path, "package")
        depot = _absolute(depot_path, "depot")
        raw = physical.capture(package, PACKAGE_BYTES, deadline_ns,
                               expected={"bytes": PACKAGE_BYTES, "sha256": PACKAGE_SHA256}, retain=True)
        members, collection = collection_members(raw, PACKAGE_SHA256)
        require(len(members) == PACKAGE_MEMBERS and set(REQUIRED_MEMBERS) <= set(members),
                "complete original package member inventory differs")
        parent = physical._directory(depot, deadline_ns)
        depot_physical = _signature(os.fstat(parent))
        _depot_inventory(physical, depot, members, depot_physical, deadline_ns)
        for name, row in members.items():
            physical.capture(depot / name, row["bytes"], deadline_ns,
                             expected={"bytes": row["bytes"], "sha256": row["sha256"]}, mode=row["mode"])
        for name in REQUIRED_MEMBERS:
            require(members[name]["mode"] == 0o500, "required native member is not executable")
        # Reopen the exact original names and reread retained descriptors.
        physical.check(deadline_ns)
        _depot_inventory(physical, depot, members, depot_physical, deadline_ns)
        binding = {
            "schema": "hepta.hia.kernel-package-physical-readback.v1",
            "package": {"path": str(package), "bytes": PACKAGE_BYTES, "sha256": PACKAGE_SHA256},
            "depot": str(depot), "depot_physical": list(depot_physical),
            "source_head": SOURCE_HEAD, "source_tree": SOURCE_TREE,
            "member_count": len(members), "collection": collection,
            "package_physical": list(physical.files[str(package)].physical),
            "member_physical": {name: list(physical.files[str(depot / name)].physical) for name in members},
            "no_authority": list(_NO_AUTHORITY),
        }
        complete = True
        return PackageReadback(_TOKEN, physical, members, depot, binding, depot_physical)
    except BaseException:
        physical.failed = True
        physical.close()
        raise
    finally:
        physical.operations.append({"operation": "original_package_and_all_installed_members",
                                    "start_ns": started, "end_ns": time.monotonic_ns(),
                                    "complete": complete, "scope": "read-only, no renewed business allowance"})
