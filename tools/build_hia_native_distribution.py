"""PEP 517 compatibility for the HIA-owned native distribution.

Cold construction, release, install, verification, source rebuild and
wheel publication execute the native coordinator. This development ABI
adapter transports arguments and projects its exact published receipts.
The independent archive reader remains available to the original gates.

"""
from __future__ import annotations

import base64
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = "hia_core-0.3.0.dist-info"
SCRIPTS = "hia_core-0.3.0.data/scripts/"
WHEEL_NAME = "hia_core-0.3.0-py3-none-linux_x86_64.whl"
METADATA = (b"Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\n"
            b"Summary: HIA Core\nRequires-Python: >=3.11\n\n")
WHEEL = (b"Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel.v1\n"
         b"Root-Is-Purelib: false\nTag: py3-none-linux_x86_64\n")
WHEEL_SET = WHEEL.replace(b"hepta.hia.native-wheel.v1", b"hepta.hia.native-wheel-set.v1")
SCHEMA = "hepta.hia.native-default-distribution.v1"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, "duplicate JSON field: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("invalid JSON numeric token: " + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _open_bound_input(path, expected, *, follow_symlinks=False):
    """Admit the actual regular descriptor before any read; transfer ownership once."""
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK
    if not follow_symlinks:
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        _require(stat.S_ISREG(opened.st_mode) and _identity(opened) == expected,
                 "native distribution input changed before readback: " + str(path))
        return os.fdopen(descriptor, "rb", buffering=0)
    except BaseException:
        try:
            os.close(descriptor)
        except OSError:
            pass
        raise


def _bounded_chunks(stream, limit):
    """Never chase a growing input beyond the original admitted extent."""
    remaining = limit
    while remaining:
        part = stream.read(min(1048576, remaining))
        if not part:
            break
        remaining -= len(part)
        yield part


def fingerprint(path, *, maximum=None):
    """Read an ordinary immutable input without following a redirected path."""
    path = Path(path).absolute()
    _require(not any(p.is_symlink() for p in (path, *path.parents)),
             "native distribution input is redirected: " + str(path))
    before = path.stat(follow_symlinks=False)
    _require(stat.S_ISREG(before.st_mode), "native distribution input is not a file: " + str(path))
    _require(maximum is None or (type(maximum) is int and 0 <= before.st_size <= maximum),
             "native distribution input exceeds its admitted extent: " + str(path))
    digest, size = sha256(), 0
    with _open_bound_input(path, _identity(before)) as stream:
        for part in _bounded_chunks(stream, before.st_size + 1):
            digest.update(part)
            size += len(part)
        after = os.fstat(stream.fileno())
    _require(_identity(before) == _identity(after)
             == _identity(path.stat(follow_symlinks=False)) and size == before.st_size,
             "native distribution input changed during readback: " + str(path))
    return {"bytes": size, "sha256": digest.hexdigest(),
            "mode": stat.S_IMODE(before.st_mode), "identity": _identity(before)}


def _content_pin(record):
    return {key: record[key] for key in ("bytes", "sha256")}


def _git_head(root):
    return subprocess.check_output(
        ["/usr/bin/git", "rev-parse", "HEAD"], cwd=root,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
        text=True, timeout=20).strip()




def _save(path, value):
    pending = path.with_suffix(path.suffix + ".pending")
    with pending.open("w") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, path)


def _process_group_absent(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except OSError:
        return False
    return False


def _wait_process_group(child, command, deadline_ns, timeout):
    """Reap the leader and observe all detached members within one deadline."""
    child.wait(timeout=max(0, (deadline_ns - time.monotonic_ns()) / 1_000_000_000))
    while True:
        remaining = (deadline_ns - time.monotonic_ns()) / 1_000_000_000
        if remaining <= 0:
            raise subprocess.TimeoutExpired(command, timeout)
        if _process_group_absent(child.pid):
            return
        time.sleep(min(0.01, remaining))


def _cleanup_process_group(child, record):
    """Bound cleanup of a failed call; never replace its original exception."""
    started = time.monotonic_ns()
    cleanup_deadline = started + 3_000_000_000
    record.update(cleanup_confirmed=False, cleanup_wall_limit_seconds=3)
    try:
        # -D keeps the detached tracer in the same process group. wait()
        # reaps only the leader, so also require that whole group to vanish.
        for termination, grace in ((signal.SIGTERM, 2), (signal.SIGKILL, 1)):
            phase_deadline = min(cleanup_deadline,
                time.monotonic_ns() + grace * 1_000_000_000)
            try:
                os.killpg(child.pid, termination)
            except ProcessLookupError:
                pass
            if child.returncode is None:
                try:
                    child.wait(timeout=max(0,
                        (phase_deadline - time.monotonic_ns()) / 1_000_000_000))
                except subprocess.TimeoutExpired:
                    pass
            while child.returncode is not None:
                if _process_group_absent(child.pid):
                    record["cleanup_confirmed"] = True
                    break
                remaining = (phase_deadline - time.monotonic_ns()) / 1_000_000_000
                if remaining <= 0:
                    break
                time.sleep(min(0.01, remaining))
            if record["cleanup_confirmed"]:
                break
    except BaseException as error:
        record["cleanup_error"] = type(error).__name__ + ": " + str(error)
    finally:
        record["cleanup_elapsed_ns"] = time.monotonic_ns() - started
    return record["cleanup_confirmed"]


def _trace_capability(output, label, deadline_ns, report, row):
    """Require actual detached tracing before starting the native owner."""
    prefix = label + ".trace-preflight"
    stdout_path, stderr_path = output / (prefix + ".stdout"), output / (prefix + ".stderr")
    trace = output / (prefix + ".exec.trace")
    command = ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-qq",
               "-e", "trace=execve,execveat", "-o", str(trace), "--", "/usr/bin/true"]
    probe = {"scope": "trace_capability_only", "passed": False,
             "native_qualification_claimed": False, "argv": command,
             "wall_limit_seconds": 5, "cleanup_wall_limit_seconds": 3}
    row["trace_preflight"] = probe
    _save(output / "build.json", report)
    started = time.monotonic_ns()
    probe_deadline_ns = min(deadline_ns, started + 5_000_000_000)
    child = None
    try:
        remaining = (probe_deadline_ns - time.monotonic_ns()) / 1_000_000_000
        _require(remaining > 0, "native trace capability unavailable: observer deadline expired")
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}, start_new_session=True)
            probe["pid"] = child.pid
            try:
                _wait_process_group(child, command, probe_deadline_ns,
                                    (probe_deadline_ns - started) / 1_000_000_000)
            except BaseException as error:
                probe["timed_out"] = isinstance(error, subprocess.TimeoutExpired)
                _require(_cleanup_process_group(child, probe),
                         "native trace capability unavailable: probe cleanup unconfirmed")
                raise
        stderr_raw = stderr_path.read_bytes()
        _require(child.returncode == 0 and stdout_path.read_bytes() == b"" and stderr_raw == b"",
                 "native trace capability unavailable: strace probe failed: "
                 + stderr_raw[:4096].decode("utf-8", errors="replace").strip())
        text = trace.read_text()
        execs = [line for line in text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
        _require(len(execs) == 1
                 and re.search(r'execve\("/usr/bin/true",.*\)\s+= 0$', execs[0]) is not None
                 and "execveat(" not in text,
                 "native trace capability unavailable: probe has no complete successful exec trace")
        probe["passed"] = True
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError("native trace capability unavailable: " + str(error)) from error
    finally:
        leader_terminal = child is not None and child.returncode is not None
        probe.update(returncode=None if child is None else child.returncode,
                     leader_terminal=leader_terminal,
                     terminal=leader_terminal and _process_group_absent(child.pid)
                              and probe.get("cleanup_confirmed", True),
                     elapsed_ns=time.monotonic_ns() - started)
        for key, path in (("stdout", stdout_path), ("stderr", stderr_path), ("trace", trace)):
            if path.exists():
                probe[key] = _content_pin(fingerprint(path))
        _save(output / "build.json", report)


def _native_call(output, label, argv, timeout, report):
    stdout_path, stderr_path = output / (label + ".stdout"), output / (label + ".stderr")
    trace = output / (label + ".exec.trace")
    command = ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-qq",
               "-e", "trace=execve,execveat", "-o", str(trace), "--", *map(str, argv)]
    row = {"label": label, "argv": list(map(str, argv)), "timeout_seconds": timeout,
           "native_descendants_only": False, "native_started": False}
    report["calls"].append(row)
    _save(output / "build.json", report)
    started = time.monotonic_ns()
    deadline_ns = started + timeout * 1_000_000_000
    child = None
    try:
        _trace_capability(output, label, deadline_ns, report, row)
        remaining = (deadline_ns - time.monotonic_ns()) / 1_000_000_000
        _require(remaining > 0, "native observer deadline expired before owner launch")
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}, start_new_session=True)
            row["pid"] = child.pid
            row["native_started"] = True
            _save(output / "build.json", report)
            _wait_process_group(child, command, deadline_ns, timeout)
        stdout_raw, stderr_raw = stdout_path.read_bytes(), stderr_path.read_bytes()
        _require(child.returncode == 0 and stderr_raw == b"",
                 "native product construction failed: " + label)
        text = trace.read_text()
        execs = [line for line in text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
        _require(len(execs) == 1 and str(argv[0]) in execs[0]
                 and all("execveat(" not in line or "AT_EMPTY_PATH" in line
                         or "<unfinished ...>" in line for line in text.splitlines()),
                 "native product construction used an unexpected descendant")
        row.update(native_descendants_only=True, execve=1, execveat=text.count("execveat("),
                   trace=_pin(trace.read_bytes()))
        return stdout_raw
    except BaseException as error:
        if child is not None:
            row["timed_out"] = isinstance(error, subprocess.TimeoutExpired)
            if not _cleanup_process_group(child, row):
                error.add_note("native owner process-group cleanup unconfirmed")
        raise
    finally:
        leader_terminal = child is not None and child.returncode is not None
        row.update(returncode=None if child is None else child.returncode,
                   leader_terminal=leader_terminal,
                   terminal=leader_terminal and _process_group_absent(child.pid)
                            and row.get("cleanup_confirmed", True),
                   elapsed_ns=time.monotonic_ns() - started)
        for key, path in (("stdout", stdout_path), ("stderr", stderr_path)):
            if path.exists():
                row[key] = _content_pin(fingerprint(path))
        _save(output / "build.json", report)


def _elf_header(raw, name, executable):
    if not raw.startswith(b"\x7fELF"):
        _require(not executable, "native command is not an ELF: " + name)
        return
    _require(len(raw) >= 64 and raw[:7] == b"\x7fELF\x02\x01\x01"
             and struct.unpack_from("<H", raw, 18)[0] == 62,
             "native member has a different ELF target: " + name)
    offset = struct.unpack_from("<Q", raw, 32)[0]
    extent, count = struct.unpack_from("<HH", raw, 54)
    _require(extent == 56 and count <= 128 and offset + extent * count <= len(raw),
             "native ELF program table is incomplete: " + name)
    _require(all(struct.unpack_from("<I", raw, offset + extent * i)[0] != 3
                 for i in range(count)), "native member requires a hosted interpreter: " + name)


def verify_native_wheel(path, expected_members=None, *, required_profile=None, expected_archive_members=None):
    """Independently read the complete native archive and RECORD."""
    path = Path(path).absolute()
    before = fingerprint(path)
    members, metadata = {}, {}
    with _open_bound_input(path, before["identity"]) as inp, zipfile.ZipFile(inp) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        _require(len(names) == len(set(names)) and 5 <= len(names) <= 388,
                 "native wheel has repeated or missing archive members")
        for info in infos:
            name = info.filename
            relative = PurePosixPath(name)
            _require(not relative.is_absolute() and all(part not in ("", ".", "..")
                     for part in relative.parts) and not info.is_dir()
                     and info.compress_type == zipfile.ZIP_STORED and info.flag_bits & 1 == 0,
                     "native wheel has an unsupported or escaping member")
            _require(not name.lower().endswith((".py", ".pyc", ".pyo", ".pth", ".rs", ".sh"))
                     and not name.endswith("/entry_points.txt"),
                     "native wheel contains a hosted language or script launcher")
            mode = info.external_attr >> 16
            _require(stat.S_ISREG(mode) and stat.S_IMODE(mode) in (0o400, 0o500),
                     "native wheel has another member kind or mode")
            h, size, prefix = sha256(), 0, bytearray()
            with archive.open(info) as stream:
                while part := stream.read(1048576):
                    h.update(part)
                    size += len(part)
                    if len(prefix) < 1048576:
                        prefix.extend(part[:1048576 - len(prefix)])
            _require(size == info.file_size and not bytes(prefix).startswith(b"#!"),
                     "native wheel member has a different size or script body")
            row = {"bytes": size, "sha256": h.hexdigest(), "mode": stat.S_IMODE(mode)}
            if name.startswith(SCRIPTS):
                leaf = name[len(SCRIPTS):]
                _require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", leaf) is not None,
                         "native wheel command path differs")
                _elf_header(bytes(prefix), leaf, bool(row["mode"] & 0o111))
                members[leaf] = row
            else:
                _require(name.startswith(DIST + "/") and name.count("/") == 1
                         and row["mode"] == 0o400 and size <= 16777216,
                         "native wheel has a member outside its complete command profile")
                metadata[name[len(DIST) + 1:]] = archive.read(info)
        _require("hia" in members and members["hia"]["mode"] == 0o500,
                 "native wheel omitted the public command")
        _require(metadata.get("METADATA") == METADATA and metadata.get("WHEEL") in (WHEEL, WHEEL_SET),
                 "native wheel metadata differs from the PEP 517 contract")
        _require(set(metadata) == {"METADATA", "WHEEL", "native-package.json", "RECORD"},
                 "native wheel metadata inventory differs")
        rows = list(csv.reader(io.StringIO(metadata["RECORD"].decode("utf-8"), newline="")))
        _require(len(rows) == len(infos) and all(len(row) == 3 for row in rows)
                 and len({row[0] for row in rows}) == len(rows)
                 and {row[0] for row in rows} == set(names),
                 "native wheel RECORD has a different complete member scope")
        pins = {SCRIPTS + n: row for n, row in members.items()}
        pins.update({DIST + "/" + n: {**_pin(raw), "mode": 0o400} for n, raw in metadata.items()})
        for name, digest, size in rows:
            if name == DIST + "/RECORD":
                _require(digest == size == "", "native RECORD self row is not empty")
            else:
                wanted = "sha256=" + base64.urlsafe_b64encode(
                    bytes.fromhex(pins[name]["sha256"])).rstrip(b"=").decode("ascii")
                _require(digest == wanted and size == str(pins[name]["bytes"]),
                         "native wheel RECORD does not bind a complete member")
        provenance = _json(metadata["native-package.json"])
        _require(type(provenance) is dict, "native wheel provenance is not an object")
        schema = provenance.get("schema")
        if schema == "hepta.hia.native-wheel-package.v1":
            profile = "legacy"
            expected_fields = {"schema", "package_sha256", "package_bytes", "member_count"}
            expected_metadata = WHEEL
        elif schema == "hepta.hia.native-wheel-set-package.v1":
            profile = "collection"
            expected_fields = {"schema", "package_sha256", "package_bytes", "member_count",
                               "volumes", "original_dispatcher_sha256", "wheel_dispatcher_sha256"}
            expected_metadata = WHEEL_SET
            _require(type(provenance.get("volumes")) is int and 1 <= provenance["volumes"] <= 4
                     and provenance["wheel_dispatcher_sha256"] == members["hia"]["sha256"],
                     "native collection provenance differs from its actual dispatcher")
        else:
            raise ValueError("unrecognized native wheel provenance")
        _require(set(provenance) == expected_fields
                 and type(provenance.get("member_count")) is int
                 and provenance["member_count"] == len(members)
                 and metadata["WHEEL"] == expected_metadata
                 and (required_profile is None or profile == required_profile),
                 "native wheel complete profile differs")
        for field in ("package_sha256", "original_dispatcher_sha256", "wheel_dispatcher_sha256"):
            if field in provenance:
                _require(type(provenance[field]) is str
                         and re.fullmatch(r"[0-9a-f]{64}", provenance[field]) is not None,
                         "native wheel provenance contains an incomplete digest")
        _require(type(provenance.get("package_bytes")) is int
                 and 24 <= provenance["package_bytes"] <= (1073872896 if profile == "collection" else 268435456),
                 "native wheel package extent differs")
        if expected_archive_members is not None:
            _require(pins == expected_archive_members,
                     "native wheel differs from its complete source-qualified archive inventory")
        if expected_members is not None:
            _require(members == expected_members,
                     "native wheel differs from the complete source-qualified release inventory")
        _require(_identity(os.fstat(inp.fileno())) == before["identity"],
                 "native wheel descriptor changed during complete readback")
    _require(fingerprint(path) == before, "native wheel changed during complete readback")
    return {"wheel": _content_pin(before), "members": members,
            "member_count": len(members), "archive_members": len(infos), "archive_member_pins": pins,
            "provenance": provenance, "profile": profile, "no_hosted_runtime_files": True}


def prepare_metadata(metadata_directory):
    from hepta import hia_agent_contract_profile as contract_profile
    if Path(contract_profile.__file__).resolve(strict=True).parents[1] != ROOT:
        raise ValueError("native construction profile must belong to the selected source")
    if contract_profile.installed_contract_profile() != contract_profile.NATIVE_C703:
        raise ValueError("native default construction requires the fixed native-c703-v1 profile")
    from tools.build_hia_native_command_wheel import expected_wheel_metadata
    metadata, wheel_metadata = expected_wheel_metadata(ROOT)
    _require(metadata == METADATA and wheel_metadata == WHEEL_SET,
             "selected native source has another default metadata profile")
    destination = Path(metadata_directory) / DIST
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "METADATA").write_bytes(metadata)
    (destination / "WHEEL").write_bytes(wheel_metadata)
    return DIST


def validate_prepared_metadata(metadata_directory):
    if metadata_directory is None:
        return
    root = Path(metadata_directory)
    if root.name != DIST:
        root = root / DIST
    for name, expected in (("METADATA", METADATA), ("WHEEL", WHEEL_SET)):
        path = root / name
        before = path.stat()
        _require(stat.S_ISREG(before.st_mode) and before.st_size == len(expected),
                 "prepared metadata is not a bounded regular file")
        # PEP 517 metadata has historically accepted stable symlinks. Preserve
        # that behavior while binding the opened regular descriptor and extent.
        with _open_bound_input(path, _identity(before), follow_symlinks=True) as inp:
            raw = b"".join(_bounded_chunks(inp, len(expected) + 1))
            _require(_identity(os.fstat(inp.fileno())) == _identity(before)
                     == _identity(path.stat()), "prepared metadata changed during readback")
        _require(raw == expected, "prepared metadata differs from the default native wheel")
    _require({p.name for p in root.iterdir()} == {"METADATA", "WHEEL"},
             "prepared native metadata has unexpected additional files")


# These functions replace the development orchestration in the public adapter.
# The native coordinator owns all stages, admission, deadlines and publication.

NATIVE_FRONTEND = "native/frontend/linux-x86_64/bin"
NATIVE_BOOTSTRAP = "native/bootstrap/linux-x86_64/bin"
NATIVE_ROOT_NAMES = (
    "hia-seed-assembly", "hia-seed-projector", "hia-seed-backend",
    "hia-seed-filter-pack", "hia-cold-qualification-driver",
    "hia-independent-subprocess", "hia-cold-process-owner",
)
NATIVE_STAGES = (
    ("bootstrap", 360), ("cold", 360), ("post-bootstrap", 360),
    ("ordinary-release", 1830), ("install", 360), ("verify", 360),
    ("installed-rebuild", 1830), ("wheel", 3600),
)


def native_distribution_observer_timeout(*, cold_only=False, reuse_cold=False):
    """Bound the existing native stages without changing their internal deadlines."""
    stages = NATIVE_STAGES[:2] if cold_only else NATIVE_STAGES
    return sum(seconds + 3 for name, seconds in stages
               if name != "cold" or not reuse_cold) + 30


def _absolute_path(value):
    _require(isinstance(value, (str, Path)), "native path is not a string or Path")
    text = str(value)
    path = Path(text)
    _require(path.is_absolute() and len(text.encode()) <= 4095
             and "\0" not in text and ".." not in path.parts,
             "native path is not an absolute bounded path")
    _require(not any(p.is_symlink() for p in (path, *path.parents)),
             "native path is redirected: " + text)
    return path


def _read_bound_file(row, captured, *, maximum=16777216, within=None):
    """Read a native receipt's exact file; this does not grant qualification."""
    _require(type(row) is dict and set(row) >= {"path", "bytes", "sha256"},
             "native receipt omitted a physical file binding")
    path = _absolute_path(row["path"])
    if within is not None:
        _require(path.is_relative_to(within), "native receipt escaped its output directory")
    _require(type(row["bytes"]) is int and 0 <= row["bytes"] <= maximum,
             "native receipt file extent differs: " + str(path))
    before = fingerprint(path, maximum=row["bytes"])
    _require(_content_pin(before) == _content_pin(row),
             "native receipt file differs: " + str(path))
    if "mode" in row:
        _require(type(row["mode"]) is int and before["mode"] == row["mode"],
                 "native receipt file mode differs: " + str(path))
    with _open_bound_input(path, before["identity"]) as inp:
        raw = b"".join(_bounded_chunks(inp, before["bytes"] + 1))
        _require(_identity(os.fstat(inp.fileno())) == before["identity"],
                 "native receipt descriptor changed during readback: " + str(path))
    _require(_pin(raw) == _content_pin(before)
             and fingerprint(path, maximum=row["bytes"]) == before,
             "native receipt file changed during readback: " + str(path))
    if str(path) in captured:
        _require(captured[str(path)] == before, "native receipt file changed between reads")
    captured[str(path)] = before
    return raw


def _publish_new(path, raw):
    path = _absolute_path(path)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        os.fchmod(stream.fileno(), 0o400)
    _require(_content_pin(fingerprint(path)) == _pin(raw), "published bridge bytes changed")


def _publish_json(path, value):
    _publish_new(path, (json.dumps(value, sort_keys=True, indent=2) + "\n").encode())


def _unchanged(captured):
    for name, expected in captured.items():
        _require(fingerprint(name) == expected, "native bridge input changed: " + name)


def _committed_source(root, head):
    _require(_git_head(root) == head, "native bridge source commit changed")
    result = subprocess.run(
        ["/usr/bin/git", "--no-replace-objects", "diff", "--no-ext-diff", "--quiet", "--exit-code", "HEAD", "--"],
        cwd=root, env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    _require(result.returncode == 0, "native bridge source differs from its committed bytes")


def _capture_native_sources(source, captured):
    authority = source / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
    row = fingerprint(authority)
    raw = _read_bound_file({"path": str(authority), **_content_pin(row)}, captured, maximum=1048576)
    document = _json(raw)
    _require(type(document) is dict and set(document) == {"schema", "paths"}
             and document["schema"] == "hepta.hia.native-source-authority.v1",
             "native source authority has another shape")
    names = document["paths"]
    _require(type(names) is list and 1 <= len(names) <= 4096
             and all(type(name) is str for name in names) and names == sorted(set(names)),
             "native source authority has an ambiguous inventory")
    # The serializer takes the union of the declared authority and the selected
    # topology. Bind the actual native capture table, not a count-only inference.
    table_path = source / "examples/hia_bootstrap/cold_build_sources.hiadat"
    table_pin = fingerprint(table_path)
    table = _read_bound_file({"path": str(table_path), **_content_pin(table_pin)},
                            captured, maximum=1048576)
    _require(len(table) >= 32 and table[:8] == b"HIATBS01"
             and struct.unpack_from("<3Q", table, 8) == (1, len(names), 0),
             "native source capture table header differs")
    table_names = []
    offset = 32
    for _ in names:
        _require(offset + 8 <= len(table), "native source capture table is truncated")
        length = struct.unpack_from("<Q", table, offset)[0]
        offset += 8
        end = offset + length
        padded = end + (-length) % 8
        _require(1 <= length <= 4095 and padded <= len(table)
                 and table[end:padded] == bytes(padded - end),
                 "native source capture table member extent differs")
        table_names.append(table[offset:end].decode("ascii"))
        offset = padded
    _require(offset == len(table) and table_names == names,
             "native topology and declared source authority differ")
    sources = {}
    for name in names:
        relative = PurePosixPath(name)
        _require(re.fullmatch(r"[A-Za-z0-9_./-]+", name) is not None
                 and relative.as_posix() == name and not relative.is_absolute()
                 and all(part not in ("", ".", "..", ".git", "__pycache__") for part in relative.parts),
                 "native source authority path escaped")
        path = source / name
        before = fingerprint(path)
        _require(0 <= before["bytes"] <= 67108864, "native source exceeds its original capture limit")
        if str(path) in captured:
            _require(captured[str(path)] == before, "native source changed before execution")
        captured[str(path)] = before
        sources[name] = _content_pin(before)
    return sources


def _frontend_inputs(source, bootstrap, frontend, head, captured):
    """Bind the delivered products to their committed derived-component manifest."""
    relative = "native/frontend/linux-x86_64/manifest.json"
    manifest_path = source / relative
    initial = fingerprint(manifest_path)
    manifest_raw = _read_bound_file({"path": str(manifest_path), **_content_pin(initial)},
                                    captured, maximum=1048576)
    tracked = subprocess.check_output(
        ["/usr/bin/git", "--no-replace-objects", "show", head + ":" + relative], cwd=source,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"), timeout=20)
    _require(tracked == manifest_raw, "native frontend manifest differs from the selected source commit")
    document = _json(manifest_raw)
    names = (*NATIVE_ROOT_NAMES, "hia-cold-build")
    product_names = ("hia-native-distribution", "hia-subprocess-wheel")
    _require(document.get("schema") == "hepta.hia.native-distribution-frontend.v1"
             and document.get("target") == "linux-x86_64"
             and document.get("entry_protocol") == "hepta.hia.native-distribution-build.v1"
             and document.get("cold_only_protocol") == "hepta.hia.native-distribution-cold.v1"
             and set(document["executables"]) == set(product_names)
             and set(document["bootstrap"]["executables"]) == set(names),
             "native frontend declaration has another entry or bootstrap domain")
    construction = document["construction"]
    _require(construction.get("method") == "seven-seed-native-assembly-projector-backend-packer"
             and construction.get("root_names") == list(NATIVE_ROOT_NAMES)
             and construction.get("root_count") == 7
             and construction.get("bootstrap_publication_count_unchanged") == 8
             and construction.get("additional_trust_roots") == 0
             and construction.get("independent_rebuilds") == 2
             and construction.get("complete_product_bytes_equal") is True
             and construction.get("native_packer_and_binder_executed") is True
             and construction.get("target_or_successor_compiler_used_for_compilation") is False
             and construction.get("source_and_inputs_unchanged") is True,
             "native frontend is not the declared independently derived component pair")
    _require(document.get("whole_cold_qualified") is False
             and document.get("whole_native_distribution_qualified") is False,
             "frontend construction must not substitute for the requested execution")
    bootstrap_raw = _read_bound_file(
        {"path": str(bootstrap.parent / "manifest.json"), **document["bootstrap"]["manifest"]},
        captured, maximum=1048576)
    bootstrap_document = _json(bootstrap_raw)
    _require(bootstrap_document.get("schema") == "hepta.hia.native-bootstrap-distribution.v1"
             and bootstrap_document.get("target") == "linux-x86_64"
             and set(bootstrap_document["executables"]) == set(names),
             "the original bootstrap declaration differs")
    _require({p.name for p in bootstrap.iterdir()} == set(names)
             and {p.name for p in frontend.iterdir()} == set(product_names)
             and {p.name for p in frontend.parent.iterdir()} == {"bin", "manifest.json", "sources.hiasxm"},
             "native executable directory has a different complete inventory")
    products = {}
    digests = []
    for name in (*names, *product_names):
        is_bootstrap = name in names
        root = bootstrap if is_bootstrap else frontend
        row = (document["bootstrap"]["executables"][name] if is_bootstrap
               else document["executables"][name])
        if is_bootstrap:
            declared = bootstrap_document["executables"][name]
            _require(declared["path"] == "bin/" + name
                     and _content_pin(declared) == _content_pin(row),
                     "bootstrap product differs from its original manifest")
        else:
            _require(row.get("path") == "bin/" + name and row.get("mode") == 0o500,
                     "native frontend product declaration differs")
        raw = _read_bound_file({"path": str(root / name), **_content_pin(row)}, captured,
                               maximum=16777216)
        actual = captured[str(root / name)]
        _require(bool(actual["mode"] & 0o100) and not actual["mode"] & 0o022,
                 "native executable lacks the protected executable mode")
        _elf_header(raw, name, True)
        products[name] = raw
        if is_bootstrap:
            digests.append(row["sha256"])
    digests.append(document["executables"]["hia-subprocess-wheel"]["sha256"])
    binding = document["entry_binding"]
    _require(binding.get("order") == [*names, "hia-subprocess-wheel"]
             and binding.get("sha256") == digests and type(binding.get("table_offset")) is int,
             "native entry companion table differs")
    entry = products["hia-native-distribution"]
    offset = binding["table_offset"]
    _require(176 <= offset <= len(entry) - 288
             and entry[offset:offset + 288] == b"".join(bytes.fromhex(value) for value in digests),
             "native entry does not contain the complete nine-input binding")
    for name, row in (("native_policy", document["native_policy"]),
                      ("native_sha", document["native_sha"]),
                      ("subprocess_policy", document["subprocess_policy"])):
        _require(type(row["bytes"]) is int and 0 < row["bytes"] <= 1048576,
                 "frontend native image extent differs: " + name)
    policy_size, sha_size = document["native_policy"]["bytes"], document["native_sha"]["bytes"]
    _require(offset + 288 <= len(entry) - policy_size - sha_size
             and _pin(entry[-sha_size:]) == document["native_sha"]
             and _pin(entry[-sha_size-policy_size:-sha_size]) == document["native_policy"]
             and _pin(products["hia-subprocess-wheel"][-document["subprocess_policy"]["bytes"]:])
                 == document["subprocess_policy"],
             "frontend products lost their complete native policy images")
    from tools.hia_native_cold_chain import manifest
    source_row = document["source_manifest"]
    _require(source_row.get("path") == "sources.hiasxm", "frontend source manifest path differs")
    source_raw = _read_bound_file({"path": str(frontend.parent / "sources.hiasxm"),
                                  **_content_pin(source_row)}, captured, maximum=1048576)
    sources = manifest(source_raw)
    _require(sources == document.get("native_sources"), "frontend source table differs from its declaration")
    required = {"examples/hia_bootstrap/" + name + ".hepta" for name in
                ("native_distribution_entry", "native_distribution_entry_packer",
                 "native_distribution_entry_bind", "subprocess_wheel", "subprocess_wheel_packer")}
    _require(required <= set(sources), "frontend omitted a production HIA source")
    for name, row in sources.items():
        _read_bound_file({"path": str(source / name), **row}, captured, maximum=67108864)
    _unchanged(captured)
    return {"path": str(manifest_path), **_pin(manifest_raw)}


def _invoke_distribution(output, *, cold_directory=None, cold_only=False):
    """Call one native owner and read its result without implementing its stages."""
    from hepta import hia_agent_contract_profile as contract_profile
    if Path(contract_profile.__file__).resolve(strict=True).parents[1] != ROOT:
        raise ValueError("native construction profile must belong to the selected source")
    if contract_profile.installed_contract_profile() != contract_profile.NATIVE_C703:
        raise ValueError("native default construction requires the fixed native-c703-v1 profile")
    _require(not sys.flags.optimize, "native distribution requires enabled assertions")
    _require(sys.platform == "linux" and os.uname().machine == "x86_64",
             "native distribution requires Linux x86-64")
    _require(not cold_only or cold_directory is None, "cold-only cannot reuse a cold directory")
    output = _absolute_path(Path(output).absolute())
    _require(output.parent.is_dir() and not output.exists(), "native output must be a new directory")
    source = _absolute_path(ROOT.absolute())
    bootstrap = _absolute_path(source / NATIVE_BOOTSTRAP)
    frontend = _absolute_path(source / NATIVE_FRONTEND)
    entry = frontend / "hia-native-distribution"
    head = _git_head(source)
    _committed_source(source, head)
    captured = {}
    frontend_manifest = _frontend_inputs(source, bootstrap, frontend, head, captured)
    source_before = _capture_native_sources(source, captured)
    _committed_source(source, head)
    control = output.with_name(output.name + ".observer")
    _absolute_path(control)
    control.mkdir(mode=0o700, parents=False, exist_ok=False)
    observer = {"schema": "hepta.hia.native-distribution-pep-observer.v1", "passed": False,
                "source_head": head, "calls": [], "qualification_granted_by_bridge": False,
                "frontend_manifest": frontend_manifest}
    _save(control / "build.json", observer)
    command = [entry, "--source", source, "--bootstrap", bootstrap,
               "--frontend", frontend, "--output", output]
    if cold_only:
        command.append("--cold-only")
    elif cold_directory is not None:
        cold_directory = _absolute_path(Path(cold_directory).absolute())
        command.extend(("--cold", cold_directory))
    expected_stages = NATIVE_STAGES[:2] if cold_only else NATIVE_STAGES
    # Each original deadline remains inside HIA. This observer only bounds the
    # sum of those stages and their existing cleanup allowances, plus transport.
    timeout = native_distribution_observer_timeout(
        cold_only=cold_only, reuse_cold=cold_directory is not None)
    try:
        stdout = _native_call(control, "native-owner", command, timeout, observer)
        _require(0 < len(stdout) <= 262144 and stdout.endswith(b"\n"),
                 "native owner returned an unbounded receipt")
        receipt_path = output / "distribution.json"
        receipt_raw = _read_bound_file({"path": str(receipt_path), **_pin(stdout)},
                                       captured, maximum=262144, within=output)
        _require(receipt_raw == stdout, "native stdout differs from its published receipt")
        receipt = _json(receipt_raw)
        expected_schema = ("hepta.hia.native-distribution-cold.v1" if cold_only
                           else "hepta.hia.native-distribution-build.v1")
        _require(type(receipt) is dict and receipt.get("schema") == expected_schema
                 and receipt.get("passed") is True
                 and receipt.get("scope") == ("cold_only" if cold_only else "distribution")
                 and receipt.get("cold_fresh") is (cold_directory is None)
                 and receipt.get("native_distribution_qualified") is (not cold_only)
                 and receipt.get("source_and_inputs_unchanged") is True
                 and receipt.get("whole_worker_or_public_qualification_claimed") is False,
                 "native owner did not publish the requested terminal scope")
        _require(receipt.get("source") == str(source) and receipt.get("bootstrap") == str(bootstrap)
                 and receipt.get("frontend") == str(frontend) and receipt.get("output") == str(output),
                 "native receipt does not bind the requested physical directories")
        actual_cold = _absolute_path(receipt["cold_directory"])
        _require(actual_cold == (output / "cold" if cold_directory is None else cold_directory),
                 "native receipt selected another cold directory")
        _require(_absolute_path(receipt["cold"]["path"]) == actual_cold / "final-cold.json"
                 and _absolute_path(receipt["compiler"]["path"]) == actual_cold / "qualification/base/B3.flat",
                 "native receipt selected another cold report or compiler")
        _read_bound_file(receipt["cold"], captured)
        _read_bound_file(receipt["compiler"], captured, maximum=1048576)
        from tools.hia_native_cold_chain import manifest
        source_raw = _read_bound_file(receipt["source_manifest"], captured, maximum=1048576, within=output)
        sources = manifest(source_raw)
        _require(type(receipt.get("source_count")) is int and len(sources) == receipt["source_count"],
                 "native receipt source count differs from its complete manifest")
        _require(sources == source_before, "native owner did not retain the complete source capture")
        for name, row in sources.items():
            _read_bound_file({"path": str(source / name), **row}, captured,
                             maximum=67108864, within=source)
        _read_bound_file(receipt["toolchain_manifest"], captured, maximum=1048576, within=output)
        stages = receipt.get("stages")
        _require(type(stages) is list and len(stages) == len(expected_stages),
                 "native owner omitted a stage receipt")
        for row, (name, seconds) in zip(stages, expected_stages):
            executed = name != "cold" or cold_directory is None
            _require(type(row) is dict and row.get("name") == name
                     and row.get("executed") is executed
                     and row.get("wall_limit_seconds") == seconds
                     and row.get("cleanup_wall_limit_seconds") == 3,
                     "native stage identity or original deadline differs: " + name)
            if executed:
                for stream in ("stdout", "stderr", "receipt"):
                    _read_bound_file(row[stream], captured, within=output)
                _require(row["stderr"]["bytes"] == 0, "native stage returned stderr: " + name)
        generations = receipt.get("generations")
        _require(type(generations) is list and len(generations) == 3,
                 "native receipt omitted a physical generation")
        for number, row in enumerate(generations, 1):
            path = actual_cold / "qualification/base" / ("B" + str(number) + ".flat")
            _require(row.get("name") == "B" + str(number)
                     and _absolute_path(row["artifact"]["path"]) == path,
                     "native generation path differs")
            _read_bound_file(row["artifact"], captured, maximum=1048576)
        _unchanged(captured)
        _committed_source(source, head)
        observer.update(passed=receipt["passed"], native_receipt={"path": str(receipt_path), **_pin(receipt_raw)},
                        physical_inputs={path: _content_pin(row) for path, row in captured.items()})
        _save(control / "build.json", observer)
        return receipt, sources, captured, observer
    except BaseException:
        observer["error"] = traceback.format_exc()
        raise
    finally:
        _save(control / "build.json", observer)


def replay_native_cold(output):
    """Publish the native cold bytes and the original location-only index ABI."""
    requested = _absolute_path(Path(output).absolute())
    index_path = requested.with_suffix(".generations.json")
    _require(not requested.exists() and not index_path.exists(), "native cold location output already exists")
    requested.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    receipt, sources, captured, observer = _invoke_distribution(
        requested.with_suffix(".native-cold"), cold_only=True)
    cold_raw = _read_bound_file(receipt["cold"], captured)
    cold = _json(cold_raw)
    rows = []
    for row in receipt["generations"]:
        artifact = row["artifact"]
        rows.append({"name": row["name"], "produced_image": artifact["path"],
                     "produced_bytes": artifact["bytes"], "produced_sha256": artifact["sha256"]})
    index = {"schema": "hepta.hia.native-cold-generation-index.v1",
             "source_head": observer["source_head"],
             "native_report": {"path": str(requested), **_pin(cold_raw)},
             "generations": rows, "location_index_only": True,
             "hosted_qualification_claimed": False}
    _unchanged(captured)
    _committed_source(ROOT, observer["source_head"])
    _publish_json(index_path, index)
    _publish_new(requested, cold_raw)
    return cold


def build(output, compiler, cold_report):
    """Keep the public ABI while HIA owns the complete provided-cold build."""
    output = _absolute_path(Path(output).absolute())
    compiler = _absolute_path(Path(compiler).absolute())
    cold_report = _absolute_path(Path(cold_report).absolute())
    inputs = {str(path): fingerprint(path) for path in (compiler, cold_report)}
    cold_directory = compiler.parent.parent.parent
    _require(compiler == cold_directory / "qualification/base/B3.flat",
             "provided compiler is not a physical native B3 location")
    actual_cold = cold_directory / "final-cold.json"
    _require(_content_pin(fingerprint(actual_cold)) == _content_pin(inputs[str(cold_report)]),
             "public cold report is not the exact native cold report")
    receipt, sources, captured, observer = _invoke_distribution(output, cold_directory=cold_directory)
    _require(_content_pin(receipt["compiler"]) == _content_pin(inputs[str(compiler)])
             and _content_pin(receipt["cold"]) == _content_pin(inputs[str(cold_report)])
             and receipt.get("installed_rebuild_equal") is True
             and receipt.get("installed_verify_passed") is True,
             "native build did not retain the provided inputs and installed rebuild")
    producer_raw = _read_bound_file(receipt["wheel_receipt"], captured, maximum=131072, within=output)
    producer = _json(producer_raw)
    _require(producer == receipt.get("wheel_qualification")
             and producer.get("schema") == "hepta.hia.native-wheel-build.v1"
             and producer.get("passed") is True and producer.get("zip_readback_verified") is True
             and producer.get("source_and_package_fenced") is True and producer.get("published") is True,
             "native wheel receipt differs from the completed owner result")
    for name in ("package", "compiler", "cold", "wheel"):
        _require(_content_pin(producer[name]) == _content_pin(receipt[name]),
                 "native wheel input or product differs: " + name)
    wheel = _absolute_path(receipt["wheel"]["path"])
    _require(wheel == output / "wheel" / WHEEL_NAME and receipt.get("wheel_path") == str(wheel),
             "native wheel escaped the public output location")
    _require(_content_pin(fingerprint(wheel)) == _content_pin(receipt["wheel"]),
             "native wheel changed before public readback")
    # These are field/format projections of the original native receipts. The
    # native owner, never this adapter, grants the three dispatch gate results.
    dispatch = dict(producer["dispatch_qualification"])
    dispatch.update(source_manifest={name: row["sha256"] for name, row in sources.items()},
                    ordinary_dispatch=producer["ordinary_dispatch"])
    producer = dict(producer, dispatch_qualification=dispatch,
                    native_receipt=receipt["wheel_receipt"], source_manifest=receipt["source_manifest"],
                    native_zip_all_bytes=producer["zip_readback_verified"],
                    complete_release_members_preserved=producer["zip_readback_verified"],
                    source_and_inputs_unchanged=receipt["source_and_inputs_unchanged"],
                    qualification_granted_by_bridge=False)
    expected = {}
    for row in producer["wheel_members"]:
        _require(set(row) == {"name", "mode", "bytes", "sha256"} and row["name"] not in expected,
                 "native wheel inventory repeated or shortened a member")
        expected[row["name"]] = {key: row[key] for key in ("mode", "bytes", "sha256")}
    archive = verify_native_wheel(wheel, required_profile="collection", expected_archive_members=expected)
    _require(archive["wheel"] == _content_pin(receipt["wheel"]),
             "independent wheel readback differs from the native published product")
    _unchanged(inputs)
    _unchanged(captured)
    _committed_source(ROOT, observer["source_head"])
    _publish_json(output / "wheel/build.json", producer)
    report = {"schema": SCHEMA, "passed": receipt["passed"],
              "profile": "complete-native-command-distribution", "source_head": observer["source_head"],
              "calls": observer["calls"], "native_receipt": observer["native_receipt"],
              "native_wheel_build": _content_pin(fingerprint(output / "wheel/build.json")),
              "archive_readback": archive, "wheel": str(wheel), "release": receipt["package"],
              "terminal_inputs_unchanged": receipt["source_and_inputs_unchanged"],
              "whole_native_delivery_qualified": False, "qualification_granted_by_bridge": False}
    _publish_json(output / "build.json", report)
    return wheel
