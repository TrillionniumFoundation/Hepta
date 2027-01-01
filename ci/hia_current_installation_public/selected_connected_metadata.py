#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export an installed subject through two real connected readonly observations.

This new metadata profile does not create a business envelope, lease, terminal
proof, installation qualification, or cross-host qualification. The caller
must first verify the complete original native installation owner and receipt.
"""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import selectors
import signal
import stat
import struct
import sys
import time
import traceback

SCHEMA = "hepta.audit.connected-installed-subject-metadata.v2"
ENTRY = ("src/mcp/runtime/hia_worker_entry.py", 47483,
         "8001508ae7a09753e8061a014d5efba80867c453fbb4b61e91590a054a0a41de")
CONNECTED = ("src/mcp/runtime/hia_worker_connected_exec_v2.py", 34066,
             "4e65edf42c25b26b5941abf79c0e615eeb7b9425171a3d5cfd248983a1a57187")
PROJECTED = "e4e71d008383a0aa59ea0b507d17923507648edc12787038c74b1d2587431580"
ORIGINAL = "62836c4de2095ee9e0a42ff8dd8c21b6547807c6f9bea1bd22ec8b3dc2c535a2"
FIELDS = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
WHOLE_SECONDS, OBSERVATION_SECONDS, CLEANUP_SECONDS = 120, 15, 3


def need(value, message):
    if not value:
        raise ValueError(message)


def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def stamp(info):
    return tuple(getattr(info, key) for key in FIELDS)


def native(info):
    return {key: getattr(info, key) for key in FIELDS}


def remaining(deadline):
    value = deadline - time.monotonic()
    need(value > 0, "original absolute deadline expired")
    return value


def normal(path, exists=True):
    path = Path(path)
    need(path.is_absolute() and path.resolve(strict=exists) == path
         and all(part not in ("", ".", "..") for part in path.parts[1:]),
         "canonical ordinary path required")
    return path


def save(path, raw):
    path = normal(path, False)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
                 | os.O_CLOEXEC, 0o600)
    try:
        pending = memoryview(raw)
        while pending:
            count = os.write(fd, pending)
            need(count > 0, "incomplete evidence write")
            pending = pending[count:]
        os.fsync(fd)
    finally:
        os.close(fd)
    return {"path": str(path), **pin(raw)}


def read(path, limit, deadline, *, allow_empty=False):
    path = normal(path)
    before_name = path.lstat()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        need(stamp(before_name) == stamp(before)
             and stat.S_ISREG(before.st_mode) and before.st_uid in (0, os.geteuid())
             and before.st_nlink == 1 and not before.st_mode & 0o022
             and (0 if allow_empty else 1) <= before.st_size <= limit,
             "bounded immutable ordinary input required")
        raw = bytearray()
        while len(raw) < before.st_size:
            remaining(deadline)
            part = os.read(fd, min(1 << 20, before.st_size - len(raw)))
            need(bool(part), "input ended before its captured extent")
            raw.extend(part)
        need(not os.read(fd, 1) and stamp(os.fstat(fd)) == stamp(before)
             == stamp(path.lstat()), "input bytes or physical identity changed")
        return bytes(raw), {"path": str(path), **pin(raw), "native9": native(before)}
    finally:
        os.close(fd)


def load_sources(root, deadline, state):
    loaded = []
    try:
        for index, (relative, size, sha) in enumerate((ENTRY, CONNECTED)):
            path = normal(root / relative)
            raw, row = read(path, 1 << 20, deadline)
            state["sources"][str(path)] = row
            state["source_bytes"][str(path)] = raw
            need(pin(raw) == {"bytes": size, "sha256": sha}, "selected Runtime source differs")
            name = "_selected_subject_source_" + str(index)
            need(name not in sys.modules, "metadata module was already loaded")
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            if index:
                module.HiaCapturedWorkerEntry = loaded[0].HiaCapturedWorkerEntry
            sys.modules[name] = module
            state["modules"][name] = module
            spec.loader.exec_module(module)
            need(normal(module.__file__) == path
                 and normal(module.__spec__.origin) == path
                 and read(path, 1 << 20, deadline) == (raw, row),
                 "import origin or complete source custody differs")
            loaded.append(module)
        loaded[1].bind_hia_connected_exec(CONNECTED[2], PROJECTED)
        return loaded[0], loaded[1]
    except BaseException as primary:
        # State is owned by the caller before any import. A partial tuple
        # assignment cannot hide the first loaded module or captured source.
        for name, module in reversed(tuple(state["modules"].items())):
            try:
                need(sys.modules.get(name) is module, "loaded module identity changed on import failure")
                sys.modules.pop(name)
                state["removed"].add(name)
            except BaseException as error:
                state["failure_cleanup"].append({"domain": "module", "name": name, "error": repr(error)})
                primary.add_note("module cleanup: " + repr(error))
        for path, before in state["sources"].items():
            try:
                actual_raw, after = read(path, 1 << 20, deadline)
                need(actual_raw == state["source_bytes"][path] and after == before,
                     "captured complete source changed on import failure")
                state["failure_rechecks"][path] = {"status": "PASS", "after": after}
            except BaseException as error:
                state["failure_rechecks"][path] = {"status": "FAIL", "error": repr(error)}
                state["failure_cleanup"].append({"domain": "source", "path": path, "error": repr(error)})
                primary.add_note("source cleanup: " + repr(error))
        raise


def physical_snapshot(entry, installed, deadline, partial):
    """Capture every original installation directory/file native9, no payload edits."""
    partial.update(files={}, directories={}, complete=False)
    def visit(fd, prefix):
        remaining(deadline)
        before = os.fstat(fd)
        entry._hr_owned(before, directory=True)
        names = sorted(os.listdir(fd), key=os.fsencode)
        need(len(names) <= 768 and len(partial["directories"]) < 768,
             "physical directory domain exceeds original bound")
        partial["directories"][prefix] = native(before)
        for name in names:
            remaining(deadline)
            relative = name if not prefix else prefix + "/" + name
            entry._hr_relative(relative)
            named = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(named.st_mode):
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                dir_fd=fd)
                try:
                    need(stamp(os.fstat(child)) == stamp(named), "physical directory open changed")
                    visit(child, relative)
                finally:
                    os.close(child)
            elif stat.S_ISREG(named.st_mode):
                need(len(partial["files"]) < 768, "physical file domain exceeds original bound")
                child = entry._hr_open(fd, name)
                try:
                    actual = os.fstat(child)
                    need(stamp(actual) == stamp(named)
                         and stamp(os.stat(name, dir_fd=fd, follow_symlinks=False)) == stamp(actual),
                         "physical file identity changed")
                    partial["files"][relative] = native(actual)
                finally:
                    os.close(child)
            else:
                raise ValueError("special or aliased object in actual installation")
        need(stamp(os.fstat(fd)) == stamp(before)
             and names == sorted(os.listdir(fd), key=os.fsencode),
             "complete physical directory changed during observation")
    with entry._hr_root(str(installed)) as root_fd:
        visit(root_fd, "")
    partial["complete"] = True
    return partial


def descriptor(fd):
    return {"native9": native(os.fstat(fd)),
            "flags": fcntl.fcntl(fd, fcntl.F_GETFD),
            "open_flags": fcntl.fcntl(fd, fcntl.F_GETFL),
            "link": os.readlink("/proc/self/fd/" + str(fd))}


def observe(entry, connected, executable, arguments, stdin_path, stdin_expected,
            original_receipt_sha, output, whole_deadline):
    """Run only the two exact readonly call sites in main; never accept argv CLI."""
    remaining(whole_deadline)
    output = normal(output, False)
    need(not output.exists(), "new observation directory required")
    output.mkdir(mode=0o700)
    started = time.monotonic()
    deadline = min(whole_deadline, started + OBSERVATION_SECONDS)
    report = {"schema": SCHEMA + ".observation", "status": "STARTED",
              "started_monotonic": started, "deadline_monotonic": deadline,
              "scope": "readonly_installed_metadata",
              "business_envelope": False, "business_lease": False,
              "business_lifecycle_qualified": False,
              "argv": [str(executable), *arguments], "closure": []}
    selected = child = selector = None
    image = anchor = stdin_fd = cwd_fd = job_fd = None
    streams = {"stdout": bytearray(), "stderr": bytearray()}
    captured_fds = {}
    executable_raw, executable_row = read(executable, 1 << 20, deadline)
    need(executable_raw[:4] == b"\x7fELF" and len(executable_raw) >= 184
         and stat.S_IMODE(executable_row["native9"]["st_mode"]) == 0o500,
         "actual readonly native image must be complete owned0500")
    stdin_raw, stdin_row = read(stdin_path, 512 << 20, deadline, allow_empty=True)
    need(pin(stdin_raw) == stdin_expected, "actual readonly stdin differs")
    report.update(executable=executable_row, stdin=stdin_row)
    try:
        image = entry._hr_seal(executable_raw, "selected-metadata-reference")
        anchor = os.open(executable, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        stdin_fd = entry._hr_seal(stdin_raw, "selected-metadata-stdin", 0o400)
        need(native(os.fstat(anchor)) == executable_row["native9"],
             "named input and original descriptor differ")
        cwd_fd = os.open(executable.parent, os.O_RDONLY | os.O_DIRECTORY
                         | os.O_NOFOLLOW | os.O_CLOEXEC)
        job_fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        for label, fd in (("reference", image), ("anchor", anchor), ("stdin", stdin_fd),
                          ("cwd", cwd_fd), ("job", job_fd)):
            captured_fds[label] = (fd, descriptor(fd))
        report["descriptors_before"] = {key: row for key, (_, row) in captured_fds.items()}
        selected = entry.HiaCapturedWorkerEntry(image, anchor, stdin_fd,
            original_receipt_sha, digest(executable_raw), digest(stdin_raw), deadline)
        image = anchor = stdin_fd = None
        protocol = {"schema": "hepta.hia.worker-connected-exec.selection.v2", "protocol": 2,
                    "source_sha256": CONNECTED[2], "projected_start_sha256": PROJECTED,
                    "original_start_sha256": ORIGINAL, "reference_capture_sha256": ENTRY[2]}
        # These are local metadata correlation labels, not a business request/envelope.
        request = {"platform": "linux", "execution_mode": "operator", "args": arguments,
                   "job_id": "readonly-" + output.name,
                   "request_digest": digest(wire({"argv": arguments, "stdin": stdin_expected,
                                                  "original_receipt_sha256": original_receipt_sha})),
                   "hia_worker_exec_protocol": protocol}
        report["metadata_correlation"] = request
        def publish(name, row):
            save(output / name, wire(row))
        child = connected.prepare_hia_connected_worker(selected, request,
            {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
             "HEPTA_RUNTIME_WORKER_ENTRY_FD": str(selected.anchor)},
            cwd_fd, lambda: os.fchdir(cwd_fd), job_fd, publish, lambda: False)
        report["stop_receipt"] = json.loads(wire(child.connected_exec_receipt))
        need(child._exec_stop_owned and not child._reaped, "original EXEC-stop custody missing")
        connected.release_hia_connected_worker(child, deadline, lambda: False)
        save(output / "worker-connected-exec-release.json", wire(child.connected_exec_receipt))
        report["release_receipt"] = json.loads(wire(child.connected_exec_receipt))
        selector = selectors.DefaultSelector()
        for name in streams:
            stream = getattr(child, name)
            os.set_blocking(stream.fileno(), False)
            selector.register(stream.fileno(), selectors.EVENT_READ, name)
        while selector.get_map() or not child._reaped:
            remaining(deadline)
            for key, _ in selector.select(min(0.02, remaining(deadline))):
                chunk = os.read(key.fd, 4097 - len(streams[key.data]))
                need(len(streams[key.data]) + len(chunk) <= 4096, "readonly stream bound exceeded")
                if chunk:
                    streams[key.data].extend(chunk)
                else:
                    selector.unregister(key.fd)
            if not child._reaped:
                pid, status_value = os.waitpid(child.pid, os.WNOHANG)
                if pid:
                    need(pid == child.pid and (os.WIFEXITED(status_value) or os.WIFSIGNALED(status_value)),
                         "unexpected direct-child wait event")
                    child._reaped = True
                    child.returncode = os.waitstatus_to_exitcode(status_value)
        report["returncode"] = child.returncode
        report["finished_observation_monotonic"] = time.monotonic()
        need(child.returncode == 0 and not streams["stderr"]
             and report["finished_observation_monotonic"] < deadline,
             "readonly native observation did not complete successfully")
        report["status"] = "PASS_READONLY_METADATA"
    except BaseException as error:
        report.update(status="FAIL", error_type=type(error).__name__,
                      error=str(error), traceback=traceback.format_exc())
    finally:
        cleanup_end = time.monotonic() + CLEANUP_SECONDS
        report["cleanup_deadline_monotonic"] = cleanup_end
        if child is not None:
            try:
                report["cleanup"] = connected._hc_cleanup(child, None, cleanup_end)
                need(child._reaped, "original metadata child not reaped")
                try:
                    os.waitpid(child.pid, os.WNOHANG)
                except ChildProcessError:
                    report["cleanup"]["ECHILD"] = True
                else:
                    raise ValueError("original child still waitable")
                try:
                    os.killpg(child.pid, 0)
                except ProcessLookupError:
                    report["cleanup"]["original_group_absent"] = True
                else:
                    raise ValueError("metadata original process group remains")
            except BaseException as error:
                report["closure"].append({"domain": "original_child", "error": repr(error)})
        for label, (fd, before) in captured_fds.items():
            try:
                after = descriptor(fd)
                report.setdefault("descriptors_after", {})[label] = after
                if label == "job":
                    keys = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink")
                    need(all(before["native9"][key] == after["native9"][key] for key in keys)
                         and all(before[key] == after[key] for key in ("flags", "open_flags", "link")),
                         "job directory descriptor custody changed")
                else:
                    need(after == before, "inherited immutable descriptor changed: " + label)
            except BaseException as error:
                report["closure"].append({"domain": label, "error": repr(error)})
        for name, operation in (
                ("selector", (lambda: selector.close()) if selector is not None else None),
                ("stdout", (lambda: child.stdout.close()) if child is not None else None),
                ("stderr", (lambda: child.stderr.close()) if child is not None else None),
                ("capture", selected.close if selected is not None else None)):
            if operation is not None:
                try:
                    operation()
                except BaseException as error:
                    report["closure"].append({"domain": name, "error": repr(error)})
        for fd in (image, anchor, stdin_fd, cwd_fd, job_fd):
            if fd is not None:
                try:
                    os.close(fd)
                except BaseException as error:
                    report["closure"].append({"domain": "descriptor_close", "error": repr(error)})
        for name, raw in streams.items():
            report[name] = save(output / (name + ".bin"), bytes(raw))
        for label, path, bound, raw, row, empty in (
                ("executable", executable, 1 << 20, executable_raw, executable_row, False),
                ("stdin", stdin_path, 512 << 20, stdin_raw, stdin_row, True)):
            try:
                actual = read(path, bound, whole_deadline, allow_empty=empty)
                report.setdefault("named_inputs_after", {})[label] = actual[1]
                need(actual == (raw, row), "readonly named input changed: " + label)
            except BaseException as error:
                report["closure"].append({"domain": "named_input_" + label, "error": repr(error)})
        report["finished_cleanup_monotonic"] = time.monotonic()
        if report["closure"] or report["finished_cleanup_monotonic"] >= whole_deadline:
            report["status"] = "FAIL"
        save(output / "REPORT.json", wire(report))
    need(report["status"] == "PASS_READONLY_METADATA" and not report["closure"],
         "actual readonly observation failed; original evidence retained")
    remaining(whole_deadline)
    return bytes(streams["stdout"]), report


def collection(raw):
    need(64 <= len(raw) <= 512 << 20, "original collection extent differs")
    magic, version, volumes, members, manifest_bytes, total, payload, reserved = struct.unpack_from("<8s7Q", raw)
    need(magic == b"HIASET01" and version == 1 and reserved == 0
         and total == len(raw) and 0 <= payload <= len(raw) - manifest_bytes
         and 1 <= volumes <= 4 and 1 <= members <= 384
         and 64 + volumes * 64 + members * 73 <= manifest_bytes <= min(131072, len(raw)),
         "original bounded collection header differs")
    return {"format": "HIASET01", **pin(raw), "volumes": volumes, "members": members,
            "manifest_bytes": manifest_bytes, "manifest_sha256": digest(raw[:manifest_bytes])}


def project_subject(entry, installed, inventory, captures, package, receipt_raw,
                    identity_raw, collection_raw):
    """Projection after real native observations; no success receipts are synthesized."""
    original = entry._hr_json_value(receipt_raw)
    identity = entry._hr_json_value(identity_raw)
    verified = entry._hr_json_value(collection_raw)
    expected_id = {"worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256"}
    need(set(identity) == expected_id and all(type(value) is str and len(value) == 64
         and all(char in "0123456789abcdef" for char in value) for value in identity.values()),
         "complete actual native Worker identity differs")
    config, parts = entry._hr_entry_sections(captures["entry"])
    table = {row["path"]: row for row in inventory["files"]}
    release = "store/" + package["sha256"]
    critical = {"entry": "hia-agent-worker", "profile": "worker.json",
                "descriptor": "evaluate-full-worker.json",
                "capsule": "evaluate-full-worker-capsule.bin",
                "launcher": release + "/hia-agent-evaluate-full-launcher"}
    need(all(name in table and pin(captures[key]) == {field: table[name][field]
             for field in ("bytes", "sha256")} for key, name in critical.items()),
         "critical installed bytes differ from complete inventory")
    need(parts[0] == b"worker.json\0" and parts[1] == captures["profile"]
         and parts[2] == release.encode("ascii") + b"\0"
         and parts[3] == b"evaluate-full-worker-capsule.bin\0"
                         + digest(captures["capsule"]).encode("ascii") + b"\0"
         and parts[4] == captures["launcher"] and parts[5] == identity_raw
         and identity["native_helpers_sha256"] == digest(captures["profile"]),
         "complete native entry configuration differs from actual observations")
    need(original.get("schema") == "hepta.hia.native-worker-install.v1"
         and original.get("installed") is True and original.get("source_attested") is True
         and original.get("production_activated") is False
         and original.get("package_sha256") == package["sha256"]
         and original.get("python_executable") == str(installed / "hia-agent-worker")
         and original.get("native_worker_executable_sha256") == digest(captures["entry"])
         and original.get("native_helpers_manifest") == str(installed / "worker.json")
         and original.get("native_helpers_sha256") == identity["native_helpers_sha256"]
         and original.get("runtime_config") == str(installed / "runtime-config.json"),
         "original native installation receipt does not bind this installation")
    need(verified.get("schema") == "hepta.hia.release-set-install.v1"
         and verified.get("published") is False and verified.get("sha256") == package["sha256"]
         and verified.get("bytes") == package["bytes"] and verified.get("files") == package["members"]
         and verified.get("volumes") == package["volumes"],
         "actual readonly native collection verifier did not confirm the complete package")
    verifier = release + "/hia-release-set"
    need(verifier in table and 184 <= table[verifier]["bytes"] <= 1 << 20
         and table[verifier]["mode"] == 0o500, "actual bounded connected verifier missing")
    roots = entry._hr_capsule_roots(captures["capsule"])
    return {"schema": "hepta.hia.worker-release-subject.v1",
        "profile": "linux-x86_64-native-worker-operator-snapshot-v1",
        "selection_kind": "operator-pinned-manifest-v1", "collection": package,
        "worker": {"installation_root": str(installed),
                   **{key: table[name] for key, name in critical.items()},
                   "entry_configuration_sha256": digest(config), "inventory": inventory,
                   "inventory_sha256": digest(wire(inventory))},
        "identity": identity, "artifact_roots": roots,
        "profile_overrides": {**identity, "python_executable": str(installed / "hia-agent-worker"),
                             "native_helpers_manifest": str(installed / "worker.json")},
        "installation_receipt": {"schema": "hepta.hia.native-worker-install.v1", **pin(receipt_raw)},
        "native_read_only_observations": {"worker_identity": pin(identity_raw),
                                         "collection_verifier": table[verifier],
                                         "collection_receipt": pin(collection_raw)}}


def run(args):
    started = time.monotonic()
    deadline = started + WHOLE_SECONDS
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
         and platform.machine() == "x86_64" and os.getuid() == os.geteuid() > 0,
         "new metadata profile requires unprivileged Linux x86-64 Python -I -B")
    runtime = normal(args.runtime_source)
    installed = normal(args.installation)
    output = normal(args.output, False)
    need(output.parent.is_dir() and not output.exists()
         and not output.is_relative_to(installed) and not installed.is_relative_to(output)
         and not output.is_relative_to(runtime), "fresh disjoint metadata output required")
    output.mkdir(mode=0o700)
    report = {"schema": SCHEMA, "status": "STARTED", "started_monotonic": started,
              "whole_deadline_monotonic": deadline, "whole_seconds": WHOLE_SECONDS,
              "per_observation_seconds": OBSERVATION_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
              "actual_python": {"executable": sys.executable, "version": sys.version,
                               "version_info": list(sys.version_info[:3])},
              "runtime_source": str(runtime), "installation": str(installed), "closure": [],
              "scope": {"business_envelope": False, "business_lease": False,
                        "worker_business_lifecycle_qualified": False, "cross_host_qualified": False,
                        "installation_qualification_inherited": False, "policy_relaxed": False,
                        "no_new_privileges_changed_by_observer": False,
                        "reference_memfd_executed": False, "readonly_native_observations": 2}}
    entry = connected = None
    import_state = {"sources": {}, "source_bytes": {}, "modules": {}, "removed": set(),
                    "failure_cleanup": [], "failure_rechecks": {}}
    physical_before = {}
    sources = import_state["sources"]
    inventory = None
    receipt_raw = receipt_row = self_raw = self_row = None
    try:
        self_raw, self_row = read(normal(Path(__file__)), 256 << 10, deadline)
        receipt_raw, receipt_row = read(args.installation_receipt, 1 << 20, deadline)
        need(receipt_row["sha256"] == args.receipt_sha256, "explicit original receipt pin differs")
        entry, connected = load_sources(runtime, deadline, import_state)
        report["source_before"] = sources
        report["observer_source"] = self_row
        report["original_installation_receipt"] = receipt_row
        physical_snapshot(entry, installed, deadline, physical_before)
        report["physical_before"] = save(output / "INSTALLATION_NATIVE9_BEFORE.json", wire(physical_before))
        with entry._hr_root(str(installed)) as root_fd:
            inventory = entry._hr_inventory(root_fd, deadline)
        bracket = {}
        physical_snapshot(entry, installed, deadline, bracket)
        report["physical_after_initial_logical_read"] = save(output / "INSTALLATION_NATIVE9_BRACKET.json", wire(bracket))
        need(bracket == physical_before, "installation physical identity changed during initial complete logical capture")
        report["inventory_before"] = save(output / "INVENTORY_BEFORE.json", wire(inventory))
        table = {row["path"]: row for row in inventory["files"]}
        package_raw, package_row = read(installed / "store.hiapack", 512 << 20, deadline)
        package = collection(package_raw)
        need("store.hiapack" in table
             and all(table["store.hiapack"][key] == package_row[key] for key in ("bytes", "sha256")),
             "actual original package differs from complete installation inventory")
        paths = {"entry": ("hia-agent-worker", 1 << 20), "profile": ("worker.json", 1 << 20),
                 "descriptor": ("evaluate-full-worker.json", 1 << 20),
                 "capsule": ("evaluate-full-worker-capsule.bin", 2 << 20),
                 "launcher": ("store/" + package["sha256"] + "/hia-agent-evaluate-full-launcher", 1 << 20)}
        captures = {}
        for name, (relative, bound) in paths.items():
            raw, row = read(installed / relative, bound, deadline)
            need(relative in table and all(row[key] == table[relative][key] for key in ("bytes", "sha256")),
                 "actual critical file differs from inventory")
            captures[name] = raw
        _, parts = entry._hr_entry_sections(captures["entry"])
        need(parts[10].endswith(b"\0"), "original native identity argv is unterminated")
        suffix = parts[10][:-1].split(b"\0")
        need(suffix and all(suffix) and all(len(arg) <= 4095 for arg in suffix),
             "original native identity argv is empty or malformed")
        identity_args = [arg.decode("utf-8") for arg in suffix]
        need("--request-json-stdin" not in identity_args,
             "business entry must not be selected by metadata exporter")
        empty = output / "empty.stdin"
        save(empty, b"")
        identity_raw, identity_report = observe(entry, connected, installed / "hia-agent-worker",
            identity_args, empty, pin(b""), args.receipt_sha256, output / "identity", deadline)
        # The native image carries the exact readonly identity response bytes.
        need(identity_raw == parts[5], "actual native identity differs from embedded complete identity")
        verifier = installed / "store" / package["sha256"] / "hia-release-set"
        collection_raw, collection_report = observe(entry, connected, verifier,
            ["verify", str(installed / "store"), package["sha256"]],
            installed / "store.hiapack", pin(package_raw), args.receipt_sha256,
            output / "collection", deadline)
        subject = project_subject(entry, installed, inventory, captures, package, receipt_raw,
                                  identity_raw, collection_raw)
        subject_raw = wire(subject)
        need(0 < len(subject_raw) <= 1 << 20, "closed subject exceeds original Runtime bound")
        report["subject"] = save(output / "SUBJECT.json", subject_raw)
        report["observations"] = {"identity": pin(wire(identity_report)),
                                  "collection": pin(wire(collection_report))}
        report["status"] = "PASS_SUBJECT_METADATA_ONLY"
    except BaseException as error:
        report.update(status="FAIL", error_type=type(error).__name__,
                      error=str(error), traceback=traceback.format_exc())
    finally:
        report["source_before"] = sources
        report["import_failure_rechecks"] = import_state["failure_rechecks"]
        report["closure"].extend(import_state["failure_cleanup"])
        # Each independent domain is attempted even if an earlier domain fails.
        if physical_before:
            after = {}
            try:
                need(entry is not None, "physical observer module unavailable")
                physical_snapshot(entry, installed, deadline, after)
                need(physical_before.get("complete") is True and after == physical_before,
                     "complete installation physical identity changed")
                report["physical_recheck_status"] = "PASS"
            except BaseException as error:
                report["physical_recheck_status"] = "FAIL"
                report["closure"].append({"domain": "installation_complete_native9", "error": repr(error)})
            finally:
                try:
                    report["physical_after"] = save(output / "INSTALLATION_NATIVE9_AFTER.json", wire(after))
                except BaseException as error:
                    report["closure"].append({"domain": "physical_after_evidence", "error": repr(error)})
                if "physical_before" not in report:
                    try:
                        report["physical_before_partial"] = save(
                            output / "INSTALLATION_NATIVE9_BEFORE_PARTIAL.json", wire(physical_before))
                    except BaseException as error:
                        report["closure"].append({"domain": "physical_before_evidence", "error": repr(error)})
        if inventory is not None:
            try:
                with entry._hr_root(str(installed)) as root_fd:
                    after = entry._hr_inventory(root_fd, deadline)
                report["inventory_after"] = save(output / "INVENTORY_AFTER.json", wire(after))
                need(after == inventory, "readonly observations changed logical installation")
            except BaseException as error:
                report["closure"].append({"domain": "installation_complete_logical_inventory", "error": repr(error)})
        for path, before in sources.items():
            try:
                actual_raw, after = read(path, 1 << 20, deadline)
                report.setdefault("source_after", {})[path] = {"status": "OBSERVED", "after": after}
                need(actual_raw == import_state["source_bytes"][path] and after == before,
                     "loaded Runtime complete source changed")
                report["source_after"][path]["status"] = "PASS"
            except BaseException as error:
                report.setdefault("source_after", {})[path] = {"status": "FAIL", "error": repr(error)}
                report["closure"].append({"domain": "runtime_source", "path": path, "error": repr(error)})
        if receipt_row is not None:
            try:
                actual = read(args.installation_receipt, 1 << 20, deadline)
                report["original_receipt_after"] = actual[1]
                need(actual == (receipt_raw, receipt_row), "original installation receipt changed")
            except BaseException as error:
                report["closure"].append({"domain": "original_native_installation_receipt", "error": repr(error)})
        if self_row is not None:
            try:
                actual = read(normal(Path(__file__)), 256 << 10, deadline)
                report["observer_after"] = actual[1]
                need(actual == (self_raw, self_row), "observer source changed")
            except BaseException as error:
                report["closure"].append({"domain": "observer_source", "error": repr(error)})
        for name, module in reversed(tuple(import_state["modules"].items())):
            try:
                selected = normal(module.__file__)
                need(str(selected) in sources and normal(module.__spec__.origin) == selected,
                     "loaded source module origin changed")
                if name not in import_state["removed"]:
                    need(sys.modules.get(name) is module, "loaded module identity changed")
                    sys.modules.pop(name)
                    import_state["removed"].add(name)
            except BaseException as error:
                report["closure"].append({"domain": "module_identity_cleanup", "module": name, "error": repr(error)})
        finished = time.monotonic()
        report["finished_monotonic"] = finished
        if report["closure"] or finished >= deadline:
            report["status"] = "FAIL"
        report_pin = save(output / "REPORT.json", wire(report))
    final = {"schema": SCHEMA + ".final", "status": report["status"],
             "report": report_pin, "deadline_monotonic": deadline,
             "final_monotonic": time.monotonic(), "closure": report["closure"],
             "actual_process_rc_zero_also_required": True}
    if final["final_monotonic"] >= deadline:
        final["status"] = "FAIL"
    save(output / "FINAL.json", wire(final))
    passed = final["status"] == "PASS_SUBJECT_METADATA_ONLY" and time.monotonic() < deadline
    print(json.dumps({"status": final["status"], "report": report_pin,
                      "returned_monotonic": time.monotonic()}, sort_keys=True))
    return 0 if passed and time.monotonic() < deadline else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("runtime-source", "installation", "installation-receipt", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--receipt-sha256", required=True)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
