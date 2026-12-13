"""Author an operator-selected native Worker release subject.

This installation/custody author uses the actual HIA collection verifier and
sealed Worker entry for read-only observations. It publishes no selection,
launches no business request, opens no Agent Store, and grants no retirement.
It does not claim that the legacy release selector accepts collection packages.
"""
from __future__ import annotations
from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import time

SCHEMA = "hepta.hia.worker-release-subject.v1"
PROFILE = "linux-x86_64-native-worker-operator-snapshot-v1"
MAX_SUBJECT_BYTES = 1 << 20
MAX_WORKER_FILES = 768
MAX_PACKAGE_BYTES = 536870912  # Existing Worker admission, not SET_LIMIT.
MAX_MEMBER_BYTES = 64 << 20  # Existing Worker product registry.
IDENTITY_FIELDS = ("worker_sha256", "backend_sha256", "catalog_sha256",
                   "native_helpers_sha256")
EXECUTION_FIELDS = (*IDENTITY_FIELDS, "python_executable", "native_helpers_manifest")

def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")

def digest(raw):
    return sha256(raw).hexdigest()

def reject(message):
    raise ValueError("native Worker release subject: " + message)

def _pin(value):
    return (type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))

def _json(raw, maximum=MAX_SUBJECT_BYTES):
    if type(raw) is not bytes or not raw or len(raw) > maximum:
        reject("bounded JSON bytes required")
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                reject("duplicate JSON field")
            result[key] = value
        return result
    try:
        value = json.loads(raw, object_pairs_hook=unique,
                           parse_constant=lambda _: reject("non-finite JSON number"))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("native Worker release subject: invalid JSON") from error
    if type(value) is not dict:
        reject("JSON object required")
    return value

def _relative(value):
    if (type(value) is not str or not value or len(os.fsencode(value)) > 4095
            or value.startswith("/") or "\0" in value
            or any(part in ("", ".", "..") for part in value.split("/"))):
        reject("canonical relative installation path required")
    return value

def _absolute(value):
    text = os.fspath(value)
    if (type(text) is not str or not text.startswith("/") or text == "/"
            or "\0" in text or len(os.fsencode(text)) > 4095
            or any(part in ("", ".", "..") for part in text.split("/")[1:])):
        reject("canonical absolute locator required")
    return text

def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def _owned(info, *, directory=False):
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid not in (0, os.geteuid())
            or info.st_mode & 0o022):
        reject("owned ordinary non-writable input required")

def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("native Worker release subject capture deadline")
    return remaining

@contextmanager
def directory(path):
    path = _absolute(path)
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for component in path.split("/")[1:]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY
                            | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = child
        _owned(os.fstat(fd), directory=True)
        yield fd
    finally:
        os.close(fd)

@contextmanager
def ordinary(root, relative):
    relative = _relative(relative)
    current = os.dup(root)
    try:
        parts = relative.split("/")
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY
                            | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=current)
            os.close(current)
            current = child
            _owned(os.fstat(current), directory=True)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NONBLOCK
                     | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=current)
        try:
            _owned(os.fstat(fd))
            yield fd
        finally:
            os.close(fd)
    finally:
        os.close(current)

def _read(fd, maximum, deadline, *, retain=True, allow_empty=False):
    before = os.fstat(fd)
    _owned(before)
    if before.st_size < int(not allow_empty) or before.st_size > maximum:
        reject("file extent exceeds the input bound")
    hasher, parts, offset = sha256(), [], 0
    while offset < before.st_size:
        _remaining(deadline)
        raw = os.pread(fd, min(1 << 20, before.st_size - offset), offset)
        if not raw:
            reject("truncated ordinary input")
        hasher.update(raw)
        if retain:
            parts.append(raw)
        offset += len(raw)
    if os.pread(fd, 1, offset) or _stamp(os.fstat(fd)) != _stamp(before):
        reject("ordinary input changed while captured")
    row = {"bytes": offset, "mode": stat.S_IMODE(before.st_mode),
           "sha256": hasher.hexdigest()}
    return row, b"".join(parts) if retain else None, _stamp(before)

def inventory(root, deadline):
    """Capture the actual complete installation, including release aliases."""
    files, directories = [], []
    def visit(fd, prefix):
        _remaining(deadline)
        before = os.fstat(fd)
        _owned(before, directory=True)
        names = sorted(os.listdir(fd), key=os.fsencode)
        if len(names) > MAX_WORKER_FILES:
            reject("directory inventory exceeds native Worker registry")
        directories.append({"path": prefix, "mode": stat.S_IMODE(before.st_mode)})
        if len(directories) > MAX_WORKER_FILES:
            reject("directory count exceeds native Worker registry")
        for name in names:
            relative = name if not prefix else prefix + "/" + name
            _relative(relative)
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY
                                | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                try:
                    if _stamp(os.fstat(child)) != _stamp(info):
                        reject("directory replaced before capture")
                    visit(child, relative)
                finally:
                    os.close(child)
            elif stat.S_ISREG(info.st_mode):
                if len(files) == MAX_WORKER_FILES:
                    reject("file count exceeds native Worker registry")
                with ordinary(fd, name) as child:
                    if _stamp(os.fstat(child)) != _stamp(info):
                        reject("file replaced before capture")
                    cap = MAX_PACKAGE_BYTES if name.endswith(".hiapack") else MAX_MEMBER_BYTES
                    row, _, _ = _read(child, cap, deadline, retain=False, allow_empty=True)
                files.append({"path": relative, **row})
            else:
                reject("installation contains a symbolic link or special file")
        if names != sorted(os.listdir(fd), key=os.fsencode) or _stamp(os.fstat(fd)) != _stamp(before):
            reject("directory changed while captured")
    visit(root, "")
    return {"files": sorted(files, key=lambda row: row["path"]),
            "directories": sorted(directories, key=lambda row: row["path"])}

def entry_configuration(raw):
    """Read the existing HIAWEC01 closure; never regenerate its code."""
    if (len(raw) < 184 or len(raw) > 1 << 20
            or raw[:8] != b"\x7fELF\x02\x01\x01\x00"):
        reject("bounded native Worker ELF required")
    eh = struct.unpack_from("<HHIQQQIHHHHHH", raw, 16)
    if eh != (2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0):
        reject("native Worker ELF header differs")
    load = struct.unpack_from("<IIQQQQQQ", raw, 64)
    stack = struct.unpack_from("<IIQQQQQQ", raw, 120)
    if (load != (1, 5, 0, 0x400000, 0x400000, len(raw), len(raw), 4096)
            or stack != (0x6474e551, 6, 0, 0, 0, 0, 0, 16)):
        reject("native Worker complete RX image or stack declaration differs")
    size, = struct.unpack_from("<Q", raw, len(raw) - 8)
    if not 104 <= size <= len(raw) - 184:
        reject("native Worker configuration extent differs")
    config = raw[-8-size:-8]
    if config[:8] != b"HIAWEC01" or struct.unpack_from("<Q", config, 8)[0] != len(config):
        reject("native Worker configuration header differs")
    at, parts = 104, []
    for index in range(11):
        offset, = struct.unpack_from("<Q", config, 16 + index * 8)
        if offset != at or len(config) - at < 8:
            reject("native Worker configuration sections differ")
        count, = struct.unpack_from("<Q", config, at)
        at += 8
        if count > len(config) - at:
            reject("truncated native Worker configuration section")
        parts.append(config[at:at+count])
        at += count
    if at != len(config):
        reject("native Worker configuration has trailing bytes")
    return config, parts

def _capsule_roots(raw):
    if len(raw) < 56 or raw[:8] != b"HIANCP01":
        reject("native evaluate-full capsule required")
    _, version, count, dossier, base, docs, artifact = struct.unpack_from("<8s6Q", raw)
    start = 56 + 48 * count + dossier + base + docs
    if (version != 1 or count == 0 or count > 768 or start > len(raw)
            or artifact != len(raw) - start or artifact < 88
            or raw[start:start+8] != b"HIARAC01"):
        reject("native Worker artifact scope differs")
    size, count = struct.unpack_from("<2Q", raw, start + 72)
    at = start + 88 + size
    if count > 32 or at > len(raw):
        reject("native Worker artifact roots exceed the original bound")
    roots = []
    for _ in range(count):
        if len(raw) - at < 8:
            reject("truncated native Worker artifact root")
        extent, = struct.unpack_from("<Q", raw, at)
        at += 8
        if extent == 0 or extent > 4095 or extent > len(raw) - at:
            reject("native Worker artifact root extent differs")
        root = os.fsdecode(raw[at:at+extent])
        _absolute(root)
        roots.append(root)
        at += extent
    if at != len(raw):
        reject("native Worker artifact scope has trailing bytes")
    return roots

@contextmanager
def sealed_executable(raw, name):
    fd = os.memfd_create(name, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        os.fchmod(fd, 0o500)
        offset = 0
        while offset != len(raw):
            count = os.write(fd, raw[offset:])
            if count <= 0:
                reject("sealed executable write incomplete")
            offset += count
        seals = (fcntl.F_SEAL_SEAL | fcntl.F_SEAL_SHRINK
                 | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
        if fcntl.fcntl(fd, fcntl.F_GET_SEALS) != seals:
            reject("executable seals differ")
        yield fd
    finally:
        os.close(fd)

def _read_only_call(raw, argv, *, deadline, timeout, stdin=None, inherited=(), environment=None):
    # Both fixed entry modes are single-process native read-only observations.
    # The runtime business dispatcher is a separate owner and must perform its
    # own sealed-image binding and durable request admission.
    with sealed_executable(raw, "hia-worker-release-observation") as executable:
        result = subprocess.run(
            ["/proc/self/fd/" + str(executable), *argv], stdin=stdin,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={"PATH": "", **(environment or {})},
            pass_fds=(executable, *inherited),
            timeout=min(timeout, _remaining(deadline)), check=False)
    if result.returncode != 0 or result.stderr or not result.stdout or len(result.stdout) > 4096:
        reject("native read-only observation did not return its complete bounded result")
    return result.stdout

def _receipt(raw):
    value = _json(raw)
    kinds = ("read", "readonly", "native", "evaluate_replay", "evaluate_intake", "evaluate_full")
    fields = {"schema", "installed", "source_attested", "production_activated",
              "package_sha256", "native_helpers_manifest", "native_helpers_sha256",
              "python_executable", "native_worker_executable_sha256",
              "hia_controller_manifest", "hia_controller_sha256"}
    fields.update("native_" + kind + "_worker_" + tail for kind in kinds
                  for tail in ("manifest", "sha256"))
    if set(value) not in (fields, fields | {"runtime_config"}):
        reject("native installation receipt fields differ")
    if (value["schema"] != "hepta.hia.native-worker-install.v1"
            or value["installed"] is not True or value["source_attested"] is not True
            or value["production_activated"] is not False
            or any(not _pin(v) for k, v in value.items() if k.endswith("_sha256"))):
        reject("complete original native installation receipt required")
    return value

def prepare(installation, runtime_config, package, install_receipt, *,
            install_receipt_sha256, deadline_seconds=120):
    """Return a reviewable immutable subject and selected profile; publish nothing."""
    if (type(deadline_seconds) not in (int, float) or isinstance(deadline_seconds, bool)
            or not 0 < deadline_seconds <= 120):
        reject("preparation deadline must be within 120 seconds")
    deadline = time.monotonic() + deadline_seconds
    installation = _absolute(installation)
    package = _absolute(package)
    receipt_path = _absolute(install_receipt)
    if not _pin(install_receipt_sha256):
        reject("original installation receipt SHA256 required")
    config = _json(runtime_config)
    selected = config.get("hia_worker")
    if type(selected) is not dict:
        reject("original configured HIA Worker profile required")
    if any(value is not None for name, value in selected.items()
           if name.startswith(("selfhost_", "hosted_scalar_object_"))):
        reject("native installed entry does not accept another producer or proof selector")
    configured_roots = selected.get("artifact_roots", [])
    if type(configured_roots) is not list:
        reject("configured artifact roots must be a list")
    with directory(str(Path(receipt_path).parent)) as receipt_root:
        with ordinary(receipt_root, Path(receipt_path).name) as fd:
            receipt_row, receipt_raw, _ = _read(fd, MAX_SUBJECT_BYTES, deadline)
    if receipt_row["sha256"] != install_receipt_sha256:
        reject("original installation receipt SHA256 differs")
    original = _receipt(receipt_raw)
    package_pin = original["package_sha256"]
    with directory(installation) as root, directory(str(Path(package).parent)) as package_root:
        root_stamp = _stamp(os.fstat(root))
        before = inventory(root, deadline)
        table = {row["path"]: row for row in before["files"]}
        def capture(name, bound):
            with ordinary(root, name) as fd:
                row, raw, _ = _read(fd, bound, deadline)
            if table.get(name) != {"path": name, **row}:
                reject("critical Worker input differs from complete inventory")
            return row, raw
        entry_row, entry_raw = capture("hia-agent-worker", 1 << 20)
        profile_row, profile_raw = capture("worker.json", 1 << 20)
        descriptor_row, descriptor_raw = capture("evaluate-full-worker.json", 1 << 20)
        capsule_row, capsule_raw = capture("evaluate-full-worker-capsule.bin", 2 << 20)
        if (entry_row["sha256"] != original["native_worker_executable_sha256"]
                or profile_row["sha256"] != original["native_helpers_sha256"]
                or descriptor_row["sha256"] != original["native_evaluate_full_worker_sha256"]):
            reject("actual Worker bytes differ from original native installation receipt")
        helper = _json(profile_raw)
        descriptor = _json(descriptor_raw)
        release = "store/" + package_pin
        launcher_name = release + "/hia-agent-evaluate-full-launcher"
        if (set(descriptor) != {"schema", "release", "launcher", "launcher_sha256",
                                "capsule", "capsule_sha256"}
                or descriptor["schema"] != "hepta.hia.evaluate-full-worker.v1"
                or descriptor["release"] != release or descriptor["launcher"] != launcher_name
                or descriptor["capsule"] != "evaluate-full-worker-capsule.bin"
                or descriptor["capsule_sha256"] != capsule_row["sha256"]
                or helper.get("release_path") != release):
            reject("collection, Worker descriptor and capsule bindings differ")
        launcher_row, launcher_raw = capture(launcher_name, 1 << 20)
        if descriptor["launcher_sha256"] != launcher_row["sha256"]:
            reject("actual Worker launcher bytes differ")
        entry_config, sections = entry_configuration(entry_raw)
        if (sections[0] != b"worker.json\0" or sections[1] != profile_raw
                or sections[2] != release.encode("ascii") + b"\0"
                or sections[3] != b"evaluate-full-worker-capsule.bin\0" + capsule_row["sha256"].encode("ascii") + b"\0"
                or sections[4] != launcher_raw):
            reject("running entry closure differs from profile, release, capsule or launcher")
        identity = _json(sections[5], 4096)
        if (set(identity) != set(IDENTITY_FIELDS)
                or any(not _pin(identity[name]) for name in IDENTITY_FIELDS)
                or identity["native_helpers_sha256"] != profile_row["sha256"]
                or identity["catalog_sha256"] != selected.get("catalog_sha256")):
            reject("same-catalog original Worker identity required")
        roots = _capsule_roots(capsule_raw)
        if roots != configured_roots:
            reject("selected Worker artifact roots differ from the original profile")
        with ordinary(root, "hia-agent-worker") as entry_anchor:
            anchor_before = _stamp(os.fstat(entry_anchor))
            actual = _read_only_call(
                entry_raw, ["-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
                            "--installation-manifest", "--native-helpers-manifest",
                            installation + "/worker.json",
                            "--expected-native-helpers-sha256", profile_row["sha256"]],
                deadline=deadline, timeout=15, inherited=(entry_anchor,),
                environment={"HEPTA_RUNTIME_WORKER_ENTRY_FD": str(entry_anchor)})
            if (_json(actual, 4096) != identity
                    or _stamp(os.fstat(entry_anchor)) != anchor_before
                    or _read(entry_anchor, 1 << 20, deadline)[1] != entry_raw):
                reject("sealed actual Worker identity or held anchor changed")
        verifier_name = release + "/hia-release-set"
        verifier_row, verifier_raw = capture(verifier_name, 2 << 20)
        with ordinary(package_root, Path(package).name) as package_fd:
            package_row, _, package_stamp = _read(package_fd, MAX_PACKAGE_BYTES, deadline, retain=False)
            header = os.pread(package_fd, 64, 0)
            if len(header) != 64:
                reject("truncated collection header")
            magic, version, volumes, members, manifest_size, extent, payload, reserved = struct.unpack("<8s7Q", header)
            if (magic != b"HIASET01" or version != 1 or reserved != 0
                    or not 1 <= volumes <= 4 or not 1 <= members <= 384
                    or not 64 + volumes * 64 + members * 73 <= manifest_size <= 131072
                    or manifest_size > extent or extent != package_row["bytes"]
                    or package_row["sha256"] != package_pin):
                reject("original bounded collection identity differs")
            manifest_raw = os.pread(package_fd, manifest_size, 0)
            if len(manifest_raw) != manifest_size:
                reject("collection manifest is incomplete")
            store_fd = os.open("store", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                               | os.O_CLOEXEC, dir_fd=root)
            try:
                _owned(os.fstat(store_fd), directory=True)
                os.lseek(package_fd, 0, os.SEEK_SET)
                verification = _read_only_call(
                    verifier_raw, ["verify", "fd:" + str(store_fd), package_pin],
                    deadline=deadline, timeout=120, stdin=package_fd,
                    inherited=(store_fd,))
            finally:
                os.close(store_fd)
            expected = {"schema": "hepta.hia.release-set-install.v1",
                        "sha256": package_pin, "files": members,
                        "bytes": extent, "published": False, "volumes": volumes}
            if (_json(verification, 4096) != expected
                    or _stamp(os.fstat(package_fd)) != package_stamp
                    or _read(package_fd, MAX_PACKAGE_BYTES, deadline, retain=False)[0] != package_row):
                reject("actual collection verification or original package changed")
        after = inventory(root, deadline)
        if after != before or _stamp(os.fstat(root)) != root_stamp:
            reject("complete Worker installation changed during preparation")

    overrides = {**identity,
                 "python_executable": installation + "/hia-agent-worker",
                 "native_helpers_manifest": installation + "/worker.json"}
    subject = {
        "schema": SCHEMA,
        "profile": PROFILE,
        "selection_kind": "operator-pinned-manifest-v1",
        "collection": {
            "format": "HIASET01", "sha256": package_pin,
            "bytes": package_row["bytes"], "volumes": volumes, "members": members,
            "manifest_bytes": len(manifest_raw), "manifest_sha256": digest(manifest_raw),
        },
        "worker": {
            "installation_root": installation,
            "entry": {"path": "hia-agent-worker", **entry_row},
            "profile": {"path": "worker.json", **profile_row},
            "descriptor": {"path": "evaluate-full-worker.json", **descriptor_row},
            "capsule": {"path": "evaluate-full-worker-capsule.bin", **capsule_row},
            "launcher": {"path": launcher_name, **launcher_row},
            "entry_configuration_sha256": digest(entry_config),
            "inventory": before, "inventory_sha256": digest(encoded(before)),
        },
        "identity": identity,
        "artifact_roots": roots,
        "profile_overrides": overrides,
        "installation_receipt": {
            "schema": original["schema"], "bytes": len(receipt_raw),
            "sha256": receipt_row["sha256"],
        },
        "native_read_only_observations": {
            "worker_identity": {"bytes": len(actual), "sha256": digest(actual)},
            "collection_verifier": {"path": verifier_name, **verifier_row},
            "collection_receipt": {"bytes": len(verification), "sha256": digest(verification)},
        },
    }
    raw = encoded(subject)
    if len(raw) > MAX_SUBJECT_BYTES:
        reject("complete immutable Worker subject exceeds one MiB")
    updated = dict(config)
    updated["hia_worker"] = {**selected, **overrides}
    return raw, updated
