"""Exercise actual versioned public cancellation with private native QA work.

The controller, bridge, audit, submit, observation, cancel, supervisor and
receipt images are real native products. The explicitly identified pause ELF
is a private lifecycle workload, not an installed HIA Worker. This gate proves
public durable control and recovery in that component profile only.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import select
import signal
import stat
import struct
import sys
import time
import traceback
import types


CONTRACT = "hepta.hia.job-control.v1"
# Linux ABI used by the original native sealed-image transports.
F_GET_SEALS = 1034


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def read_file(path, maximum=64 << 20, *, directory_bindings=None):
    """Capture one regular file through a held, no-symlink directory chain."""
    require(path.is_absolute() and all(part not in ("", ".", "..") for part in path.parts[1:]),
            "lifecycle read path is not absolute and normalized")
    directories, links, descriptor = [], [], None
    try:
        directories.append(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            parent = directories[-1]
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=parent)
            directories.append(child)
            value = os.fstat(child)
            links.append((parent, part, child, value.st_dev, value.st_ino))
        parent = directories[-1]
        descriptor = os.open(path.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        value = os.fstat(descriptor)
        require(stat.S_ISREG(value.st_mode) and value.st_nlink == 1 and value.st_uid == os.geteuid()
                and 0 <= value.st_size <= maximum,
                "lifecycle input is not a bounded ordinary private owner file: " + str(path))
        chunks, count = [], 0
        while True:
            block = os.read(descriptor, min(65536, maximum + 1 - count))
            if not block:
                break
            chunks.append(block)
            count += len(block)
            require(count <= maximum, "lifecycle input grew beyond its bound")
        require(stamp(os.fstat(descriptor)) == stamp(value)
                and stamp(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) == stamp(value)
                and count == value.st_size, "held lifecycle file changed during full readback")
        for parent_fd, name, child_fd, device, inode in links:
            held = os.fstat(child_fd)
            named = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            require(stat.S_ISDIR(named.st_mode) and (held.st_dev, held.st_ino) == (device, inode)
                    and (named.st_dev, named.st_ino) == (device, inode),
                    "lifecycle directory authority changed during complete readback")
        if directory_bindings is not None:
            current = Path("/")
            for _, name, child_fd, device, inode in links:
                current = current / name
                directory_value = os.fstat(child_fd)
                directory_bindings[str(current)] = {"device": device, "inode": inode,
                    "uid": directory_value.st_uid, "mode": stat.S_IMODE(directory_value.st_mode)}
        raw = b"".join(chunks)
        return raw, {"bytes": count, "sha256": digest(raw), "mode": stat.S_IMODE(value.st_mode)}
    finally:
        if descriptor is not None:
            os.close(descriptor)
        for descriptor in reversed(directories):
            os.close(descriptor)


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "lifecycle JSON contains duplicate object fields")
        value[key] = item
    return value


def read_json(path, maximum=1 << 20, *, directory_bindings=None):
    raw, identity = read_file(path, maximum, directory_bindings=directory_bindings)
    value = json.loads(raw, object_pairs_hook=unique_object)
    return value, identity, raw


def pin(path):
    return read_file(path)[1]


def pause_elf():
    # Actual native work fixture: wait for signals, with the kernel's ordinary
    # SIGTERM behavior. It emits no synthetic business result or terminal ACK.
    code = bytes.fromhex("b8220000000f05ebf7")
    size = 176 + len(code)
    return (b"\x7fELF\x02\x01\x01" + bytes(9)
            + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1, 0x4000B0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
            + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
            + struct.pack("<IIQQQQQQ", 0x6474E551, 6, 0, 0, 0, 0, 0, 16) + code)


def load_observer(path, expected):
    raw, identity = read_file(path, 1 << 20)
    require(identity["sha256"] == expected, "selected public transport observer differs")
    module = types.ModuleType("job_control_v1_admission_observer")
    module.__file__ = str(path)
    module.__spec__ = importlib.util.spec_from_file_location(module.__name__, path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    require(pin(path)["sha256"] == expected, "public transport observer changed on import")
    return module


def body(result):
    value = result.get("result", {}).get("structuredContent")
    require(isinstance(value, dict), "actual public call did not return its structured tool result")
    return value


def live(descriptor):
    return not select.select([descriptor], [], [], 0)[0]


def process_identity(pid):
    root = Path("/proc") / str(pid)
    raw = (root / "stat").read_bytes()
    tail = raw[raw.rfind(b")") + 2:].split()
    require(len(tail) >= 20 and root.stat().st_uid == os.geteuid(), "owned process identity cannot be read")
    return {"pid": pid, "uid": root.stat().st_uid, "starttime": int(tail[19]),
            "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}


def sealed_process_image(identity, descriptor, expected):
    """Read a proved live PID's kernel executable handle, not a supplied path."""
    require(0 < len(expected) <= 64 << 20 and live(descriptor)
            and process_identity(identity["pid"]) == identity,
            "process identity differs before sealed image capture")
    process_directory = image = current_image = None
    try:
        process_directory = os.open("/proc/" + str(identity["pid"]),
                                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        require(os.fstat(process_directory).st_uid == os.geteuid(), "process directory owner differs")
        # /proc/<owned PID>/exe is the kernel magic link for that process.
        # Following this single fixed name is required to read a sealed memfd.
        image = os.open("exe", os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK,
                        dir_fd=process_directory)
        before = os.fstat(image)
        seals = fcntl.fcntl(image, F_GET_SEALS)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 0
                and before.st_uid == os.geteuid() and before.st_size == len(expected)
                and seals & 15 == 15, "actual process image is not the selected immutable sealed memfd")
        chunks, count = [], 0
        while count <= len(expected):
            block = os.read(image, min(65536, len(expected) + 1 - count))
            if not block:
                break
            chunks.append(block)
            count += len(block)
        raw = b"".join(chunks)
        require(raw == expected and stamp(os.fstat(image)) == stamp(before)
                and fcntl.fcntl(image, F_GET_SEALS) == seals,
                "complete sealed process bytes differ from the captured selected image")
        current_image = os.open("exe", os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK,
                                dir_fd=process_directory)
        require(stamp(os.fstat(current_image)) == stamp(before)
                and fcntl.fcntl(current_image, F_GET_SEALS) == seals
                and live(descriptor) and process_identity(identity["pid"]) == identity,
                "actual process executable or identity changed during complete image readback")
        return {"bytes": count, "sha256": digest(raw), "device": before.st_dev,
                "inode": before.st_ino, "seals": seals, "nlink": before.st_nlink,
                "scope": "held pidfd plus current kernel executable handle"}
    finally:
        for value in (current_image, image, process_directory):
            if value is not None:
                os.close(value)


def archived_record(state, filename, expected):
    """Validate the profile's original immutable v11 anchor and record bytes."""
    anchor_path = state / ".request-archive-v11-anchor.json"
    anchor_directories, archive_directories = {}, {}
    anchor, anchor_pin, _ = read_json(anchor_path, 2048, directory_bindings=anchor_directories)
    require(set(anchor) == {"root_device", "root_inode", "archive_device", "archive_inode"}
            and all(type(value) is int and value >= 0 for value in anchor.values()),
            "original request archive v11 anchor fields differ")
    root = anchor_directories[str(state)]
    require((anchor["root_device"], anchor["root_inode"]) == (root["device"], root["inode"])
            and root["uid"] == os.geteuid(), "original archive anchor does not name the held private root")
    directory = state / "request-archive-v11"
    _, archive_pin = read_file(directory / filename, 32768, directory_bindings=archive_directories)
    archive = archive_directories[str(directory)]
    require(archive_directories[str(state)] == root and archive["uid"] == os.geteuid()
            and (anchor["archive_device"], anchor["archive_inode"]) == (archive["device"], archive["inode"])
            and archive_pin == expected and pin(anchor_path) == anchor_pin,
            "original anchored archive does not retain the complete exact new audit record")
    return {"layout": "request-archive-v11", "anchor": anchor_pin,
            "directory_binding": anchor, "record": archive_pin}


def audit_records(state):
    directory = state / "request-audit"
    if not directory.exists():
        return {}
    result = {}
    for path in sorted(directory.iterdir()):
        require(len(result) < 512 and path.name.endswith(".json"), "private audit inventory exceeded its original layout")
        value, identity, _ = read_json(path, 32768)
        require(path.name == value["request_id"] + ".json", "private audit record identity differs")
        require(pin(path) == identity, "private audit record changed during decoding")
        result[path.name] = {"pin": identity, "value": value}
    return result


def bind_job(state, operation, remote_jobs, workload, arguments, controller, selected_manifest):
    job_id = operation["job_id"]
    require(job_id and all(ch.isalnum() or ch in "_-" for ch in job_id), "published native job name differs")
    record = state / "jobs" / (job_id + ".json")
    value, record_pin, _ = read_json(record, 4 << 20)
    remote = Path(value["remote_job_dir"])
    require(remote == remote_jobs / "jobs" / job_id and remote.resolve() == remote,
            "public job did not publish in its exact private QA namespace")
    require(value["id"] == job_id and value["host"] == operation["host"]
            and value["executable"] == str(workload), "published request authority differs")
    started_path = remote / "started.json"
    started, started_pin, _ = read_json(started_path, 16384)
    request, request_pin, _ = read_json(remote / "request.json", 1 << 20)
    require(request["job_id"] == job_id and request["job_dir"] == str(remote)
            and request["request_digest"] == value["request_digest"]
            and request["request_fingerprint"] == value["request_digest"]
            and request["executable"] == str(workload) and request["args"] == value["args"]
            and request["cwd"] == value["cwd"] and request["unit"] == value["unit"]
            and request["launch_nonce"] == started["launch_nonce"]
            and request["stdin_path"] == str(remote / "stdin.bin")
            and type(request["terminal_publication_protocol"]) is int
            and request["terminal_publication_protocol"] == 1,
            "remote launch request is not bound to the exact controller record and owner nonce")
    require(request["hia_terminal_publisher"] == {
                "encoder": selected_manifest["files"]["hia-worker-prepare"],
                "writer": selected_manifest["files"]["hia-job-receipt"],
                "supervisor": selected_manifest["files"]["hia-job-supervisor"]},
            "original terminal publisher does not name the exact selected native roles")
    worker_request, stdin_pin, _ = read_json(remote / "stdin.bin", 524288)
    preimage = {key: item for key, item in worker_request.items() if key != "request_sha256"}
    canonical = json.dumps(preimage, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    require(worker_request.get("tool") == "hia_describe" and worker_request.get("arguments") == arguments
            and worker_request.get("request_sha256") == operation["request_sha256"]
            and digest(canonical) == operation["request_sha256"],
            "original Worker stdin does not commit the accepted operation and exact original arguments")
    supervisor = started["supervisor_pid"]
    require(type(supervisor) is int and supervisor > 1 and started["job_id"] == job_id
            and started["supervisor_uid"] == os.geteuid(), "native started receipt does not name this private job owner")
    identity = process_identity(supervisor)
    require(started["supervisor_identity"] == {"kind": "proc_start_ticks", "value": identity["boot"] + ":" + str(identity["starttime"])},
            "supervisor started identity no longer names the live process")
    children = [int(item) for item in (Path("/proc") / str(supervisor) / "task" / str(supervisor) / "children").read_text().split()]
    child, child_pin, _ = read_json(remote / "child.json", 16384)
    worker = child.get("pid")
    require(type(worker) is int and worker > 1 and worker in children,
            "original child receipt does not name a live child of the bound native supervisor")
    worker_identity = process_identity(worker)
    require(child == {"pid": worker, "identity": {"kind": "proc_start_ticks",
                    "value": worker_identity["boot"] + ":" + str(worker_identity["starttime"])}},
            "native child receipt differs from the selected actual QA process")
    intent, intent_pin, _ = read_json(remote / "owner-intent.json", 16384)
    require(intent == started, "native owner intent and published started receipt differ")
    worker_raw, worker_pin = read_file(workload)
    supervisor_raw, supervisor_pin = read_file(controller / "hia-job-supervisor")
    require(supervisor_pin["sha256"] == selected_manifest["files"]["hia-job-supervisor"],
            "selected supervisor source image differs from its exact controller manifest")
    descriptors = []
    try:
        descriptors.append(os.pidfd_open(supervisor, 0))
        descriptors.append(os.pidfd_open(worker, 0))
        require(all(live(fd) for fd in descriptors), "private job exited before controlled lifecycle observation")
        require(process_identity(supervisor) == identity and process_identity(worker) == worker_identity,
                "private process identity changed across pidfd acquisition")
        supervisor_image = sealed_process_image(identity, descriptors[0], supervisor_raw)
        worker_image = sealed_process_image(worker_identity, descriptors[1], worker_raw)
        children_after = [int(item) for item in (Path("/proc") / str(supervisor) / "task" / str(supervisor) / "children").read_text().split()]
        require(worker in children_after and all(live(fd) for fd in descriptors)
                and process_identity(supervisor) == identity and process_identity(worker) == worker_identity,
                "private native parent/child custody changed after sealed image readback")
        require(pin(record) == record_pin and pin(started_path) == started_pin
                and pin(remote / "child.json") == child_pin and pin(remote / "request.json") == request_pin
                and pin(remote / "owner-intent.json") == intent_pin and pin(workload) == worker_pin,
                "native job binding changed during identity capture")
    except Exception:
        for descriptor in descriptors:
            os.close(descriptor)
        raise
    return {"record": str(record), "record_pin": record_pin, "started_pin": started_pin,
            "request": request, "request_pin": request_pin, "child_pin": child_pin,
            "worker_request": worker_request, "stdin_pin": stdin_pin,
            "owner_intent_pin": intent_pin, "started": started,
            "actual_supervisor_image": supervisor_image, "actual_worker_image": worker_image,
            "remote_job_dir": str(remote), "supervisor": identity, "worker": worker_identity,
            "launch_nonce": started["launch_nonce"]}, descriptors


def terminal_evidence(binding, operation, cancel_window):
    """Independently read original published evidence, never public booleans alone."""
    root = Path(binding["remote_job_dir"])
    for name, expected in (("request.json", binding["request_pin"]),
                           ("stdin.bin", binding["stdin_pin"]),
                           ("started.json", binding["started_pin"]),
                           ("owner-intent.json", binding["owner_intent_pin"]),
                           ("child.json", binding["child_pin"])):
        require(pin(root / name) == expected, "original launch/owner/child binding changed before terminal proof")
    require(pin(Path(binding["record"])) == binding["record_pin"], "original controller job changed before terminal proof")
    terminal, terminal_pin, raw_terminal = read_json(root / "exit.json")
    witness, witness_pin, _ = read_json(root / "exit.witness.json", 4096)
    cancellation, cancellation_pin, _ = read_json(root / "cancel-request.json", 16384)
    native, native_pin = read_file(root / "native-exit.bin", 128)
    require(len(native) == 128, "native process receipt length differs")
    words = struct.unpack("<16Q", native)
    signed_code = struct.unpack_from("<q", native, 8)[0]
    require(words[0] == 3544423351558687048 and signed_code == -signal.SIGTERM
            and words[2] == 2 and words[3] == signal.SIGTERM
            and words[4] == binding["worker"]["pid"]
            and words[5:12] == (0, 0, 0, 0, 0, 0, 0)
            and words[12] == 1 and words[13] == 1 and words[15] == 1
            and 0 < words[14] < 120_000_000_000,
            "native receipt does not prove original child reaped by cancellation SIGTERM with durable empty output")
    for value in (terminal, witness, cancellation):
        require(value.get("job_id") == operation["job_id"] and value.get("launch_nonce") == binding["launch_nonce"],
                "terminal/cancel receipt lost the exact original job and launch nonce")
    require(type(terminal.get("terminal_publication_protocol")) is int
            and terminal["terminal_publication_protocol"] == 1
            and type(witness.get("terminal_publication_protocol")) is int
            and witness["terminal_publication_protocol"] == 1
            and witness.get("exit_sha256") == digest(raw_terminal),
            "independent original terminal witness does not commit the exact exit bytes")
    require(terminal.get("cancelled") is True and terminal.get("timed_out") is False
            and terminal.get("exit_code") == -signal.SIGTERM
            and terminal.get("output_complete") is True and terminal.get("output_durable") is True
            and terminal.get("effect_outcome") != "unknown",
            "original terminal receipt reports timeout, incomplete custody, or a different child outcome")
    cancelled_at = cancellation.get("at_unix_ms")
    require(type(cancelled_at) is int and cancel_window[0] <= cancelled_at <= cancel_window[1]
            and type(terminal.get("at_unix_ms")) is int and terminal["at_unix_ms"] >= cancelled_at
            and cancelled_at >= binding["started"]["at_unix_ms"],
            "cancellation receipt does not belong to this actual public cancel time window")
    for stream in ("stdout", "stderr"):
        require(terminal["log_bytes"][stream] == {"seen": 0, "stored": 0}
                and terminal["log_eof"][stream] is True and terminal["log_errors"][stream] is None
                and terminal["log_synced"][stream] is True and terminal["log_truncated"][stream] is False
                and pin(root / (stream + ".log"))["bytes"] == 0,
                "independent private fixture log custody differs")
    for name, identity in (("exit.json", terminal_pin), ("exit.witness.json", witness_pin),
                           ("cancel-request.json", cancellation_pin), ("native-exit.bin", native_pin)):
        require(identity["mode"] == 0o600 and pin(root / name) == identity,
                "terminal publication bytes or private modes changed during full proof")
    return {"request_binding": binding["request_pin"], "exit": {"pin": terminal_pin, "value": terminal},
            "witness": {"pin": witness_pin, "value": witness},
            "cancel_request": {"pin": cancellation_pin, "value": cancellation},
            "native_receipt": {"pin": native_pin, "words": list(words), "exit_code": signed_code},
            "independent_original_publication_checked": True, "private_qa_workload_only": True}


def crash_owned_mcp(wire):
    require(wire.process.poll() is None, "private MCP was already absent before the crash control")
    reap_deadline = time.monotonic() + 3
    signal.pidfd_send_signal(wire.pidfd, signal.SIGKILL)
    code = wire.process.wait(timeout=max(0.001, reap_deadline - time.monotonic()))
    require(time.monotonic() < reap_deadline and code == -signal.SIGKILL,
            "private MCP did not reap under the exact sent crash signal within three seconds")
    wire.process.stdin.close()
    deadline = time.monotonic() + 3
    streams = {wire.process.stdout.fileno(): "stdout", wire.process.stderr.fileno(): "stderr"}
    while streams:
        remaining = deadline - time.monotonic()
        require(remaining > 0, "crashed MCP did not release the captured transcript descriptors")
        ready, _, _ = select.select(list(streams), [], [], remaining)
        require(ready, "crashed MCP transcript did not become ready")
        for fd in ready:
            raw = os.read(fd, 65536)
            if not raw:
                del streams[fd]
            elif fd == wire.process.stdout.fileno():
                wire.stdout_raw.extend(raw)
                wire.pending.extend(raw)
            else:
                wire.stderr_raw.extend(raw)
            require(len(wire.stdout_raw) <= 16 << 20 and len(wire.stderr_raw) <= 1 << 20,
                    "crash transcript exceeded its bound")
    require(time.monotonic() < deadline and not wire.pending and not wire.stderr_raw,
            "crash observation has uncorrelated output or exceeded its separate three-second drain")
    os.close(wire.pidfd)
    (wire.directory / "stdin.bin").write_bytes(wire.stdin_raw)
    (wire.directory / "stdout.bin").write_bytes(wire.stdout_raw)
    (wire.directory / "stderr.bin").write_bytes(wire.stderr_raw)
    (wire.directory / "frames.json").write_bytes(json.dumps(wire.frames).encode())
    return {"signal": "SIGKILL", "scope": "exact pidfd-bound private MCP leader only",
            "exit_code": code, "stdout_eof": True, "stderr_eof": True, "extra_stdout_bytes": 0}


def execute(observer, controller, ssh_target, output):
    state = output / "controller-state"
    remote_jobs = output / "remote-jobs"
    install = output / "qa-workload"
    worker_state = output / "qa-worker-state"
    artifact_root = output / "qa-artifacts"
    for path in (install, worker_state, artifact_root):
        path.mkdir(mode=0o700)
    workload = install / "hia-subprocess"
    workload.write_bytes(pause_elf())
    workload.chmod(0o500)
    workload_pin = pin(workload)
    selected_manifest, selected_manifest_pin, _ = read_json(controller / "hia-controller.json")
    config = observer.fixture(controller, state)
    host = config["hosts"]["rog"]
    for key, role in (("entry", "hia-job-entry"), ("submit", "hia-job-submit"),
                      ("observation", "hia-job-observation"), ("cancel", "hia-job-cancel"),
                      ("launcher", "hia-job-launch")):
        require(host["native_jobs"][key] == {"executable": str(controller / role),
                    "sha256": selected_manifest["files"][role]},
                "private fixture authority differs from the captured selected controller manifest")
    host.update(ssh_target=ssh_target, remote_state_dir=str(remote_jobs),
                allowed_read_path_prefixes=[str(output)], allowed_write_path_prefixes=[str(worker_state)])
    profile = config["hia_worker"]
    profile.update(python_executable=str(workload), working_directory=str(install),
                   state_root=str(worker_state), artifact_roots=[str(artifact_root)],
                   worker_sha256=workload_pin["sha256"], backend_sha256=workload_pin["sha256"],
                   timeout_seconds=120)
    del profile["native_helpers_manifest"]
    del profile["native_helpers_sha256"]
    config_path = output / "config.json"
    config_path.write_bytes(observer.encode(config))
    config_path.chmod(0o600)
    config_pin = pin(config_path)
    manifest = controller / "hia-controller.json"
    require(pin(manifest) == selected_manifest_pin, "selected controller manifest changed during private fixture construction")
    argv = [str(controller / "hia-mcp-service"), str(config_path), config_pin["sha256"],
            str(manifest), selected_manifest_pin["sha256"]]
    report = {"schema": "hepta.hia.job-control-public-lifecycle-component.v1", "passed": False,
              "whole_cold_qualified": False, "installed_worker_claimed": False,
              "business_result_qualified": False, "qa_workload": {"kind": "native pause ELF", **workload_pin},
              "argv": argv, "config": config_pin, "cases": [], "accepted_operations": [],
              "observed_rpc_results": [], "mcp_sessions": [], "audit_publications": [], "cleanup": []}
    wire, active_descriptors = None, []
    sequence = 0
    known_jobs = {}
    audit_owner = None

    def start_session(label):
        folder = output / label
        folder.mkdir(mode=0o700)
        current = observer.Wire(argv, folder)
        try:
            result, _ = current.call(observer.INIT)
            require(result.get("result", {}).get("protocolVersion") == "2025-11-25", "private native initialization differs")
            current.send(observer.encode(observer.READY), time.monotonic() + 15)
            return current
        except Exception:
            try:
                report["mcp_sessions"].append(current.close())
            except Exception as exc:
                report["cleanup"].append({"scope": "private MCP initialization", "error": str(exc)})
            raise

    def call(name, arguments):
        nonlocal sequence, audit_owner
        sequence += 1
        before = audit_records(state)
        request = {"jsonrpc": "2.0", "id": "lifecycle-" + str(sequence), "method": "tools/call",
                   "params": {"name": name, "arguments": arguments}}
        result, elapsed = wire.call(request)
        observed = {"request": request, "response": result, "seconds": elapsed}
        (output / (f"call-{sequence:03d}.json")).write_bytes(observer.encode(observed))
        report["observed_rpc_results"].append(observed)
        after = audit_records(state)
        if name.startswith("hia_"):
            added = set(after) - set(before)
            require(len(added) == 1 and all(after.get(key) == value for key, value in before.items()),
                    "public HIA request did not publish exactly one attributable audit record")
            filename = next(iter(added))
            entry = after[filename]
            value = entry["value"]
            require(value["tool_name"] == name, "public request audit tool name differs")
            if name in ("hia_job_status_v1", "hia_job_cancel_v1"):
                payload = body(result)
                expected_state = "unknown"
                if payload.get("contract_version") == CONTRACT:
                    if payload.get("status") == "completed":
                        expected_state = "completed"
                    elif payload.get("status") == "rejected" and isinstance(payload.get("error"), dict):
                        error = payload["error"]
                        if error.get("code") in ("HIA_JOB_BINDING_NOT_FOUND", "HIA_JOB_OPERATION_MISMATCH",
                                                 "HIA_JOB_CONTROL_UNSUPPORTED_TRANSPORT") \
                                and error.get("automatic_operation_retry") is False:
                            expected_state = "failed"
                require(value["state"] == expected_state,
                        "public control audit state differs from its exact dispatch outcome")
            else:
                require(value["state"] in ("completed", "failed"),
                        "public request audit terminal dispatch state differs")
            if audit_owner is None:
                audit_owner = value["owner"]
            require(value["owner"] == audit_owner and len(audit_owner) == 64
                    and all(ch in "0123456789abcdef" for ch in audit_owner),
                    "public request audit changed its current native session owner")
            archive = archived_record(state, filename, entry["pin"])
            report["audit_publications"].append({"rpc_id": request["id"], "tool": name,
                                                 "record": entry, "archive": archive})
        else:
            require(after == before, "public metadata query changed retained request records")
        return result

    def same_inventory():
        require(observer.jobs(state) == known_jobs, "public status/cancel/recovery changed the complete durable job inventory")

    def audit_views():
        retained = audit_records(state)
        expected = [{key: row["value"][key] for key in
                     ("request_id", "tool_name", "state", "accepted_unix_ms", "elapsed_ms")}
                    for row in retained.values() if row["value"]["owner"] == audit_owner]
        expected.sort(key=lambda row: (row["accepted_unix_ms"], row["request_id"]))
        require(0 < len(expected) <= 128 and {"hia_job_status_v1", "hia_job_cancel_v1"}
                <= {row["tool_name"] for row in expected}, "current session lacks actual audited public controls")
        observations = []
        for name in ("request_history", "request_archive"):
            observed, cursor = [], None
            for page_number in range(4):
                arguments = {"limit": 32}
                if cursor is not None:
                    arguments["after_id"] = cursor
                response = call(name, arguments).get("result", {})
                require(response.get("isError") is False and len(response.get("content", [])) == 1
                        and response["content"][0].get("type") == "text", "actual audit query refused new public tool names")
                page = json.loads(response["content"][0]["text"])
                require(page.get("automatic_operation_retry") is False and page.get("history_is_live") is True
                        and len(page["requests"]) <= 32, "actual audit query changed its original metadata semantics")
                if name == "request_history":
                    require(page.get("session_scope") == "native_mcp_session_only"
                            and page.get("cross_session_resume") is False, "history changed its original owner boundary")
                else:
                    require(page.get("total") == len(expected) and page.get("contains_parameters_or_output") is False,
                            "archive total or public data scope differs")
                observed.extend(page["requests"])
                cursor = page["next_after_id"]
                observations.append({"tool": name, "page": page_number, "response": page})
                if cursor is None:
                    break
            require(cursor is None and observed == expected, "history/archive omitted, changed, or duplicated actual current-owner records")
        require(audit_records(state) == retained, "public audit readback changed the exact retained records")
        same_inventory()
        return observations

    def terminal(arguments, operation, descriptors, binding, cancel_window):
        deadline = time.monotonic() + 30
        observations = []
        while True:
            require(time.monotonic() < deadline, "terminal publication exceeded its 30-second component gate")
            response = body(call("hia_job_status_v1", {"tool": "hia_describe", "arguments": arguments,
                                                       "operation": operation}))
            require(time.monotonic() < deadline, "terminal response returned after the 30-second component gate")
            same_inventory()
            require(response.get("contract_version") == CONTRACT and response.get("operation") == operation
                    and response.get("status") == "completed",
                    "public terminal observation was not bound to the original accepted operation")
            observations.append(response)
            result = response.get("result", {})
            if result.get("terminal_publication_confirmed") is True:
                require(result.get("action") == "status" and result.get("state") == "cancelled"
                        and result.get("business_result_qualified") is False
                        and result.get("complete_output_bytes_read") is False, "public status promoted cancellation to business output")
                if all(not live(fd) for fd in descriptors):
                    proof = terminal_evidence(binding, operation, cancel_window)
                    same_inventory()
                    require(all(not live(fd) for fd in descriptors) and time.monotonic() < deadline,
                            "complete terminal evidence returned after the original 30-second component gate")
                    return observations, proof
            else:
                require(response.get("status") == "completed" and result.get("terminal_publication_confirmed") is False,
                        "terminal observation failed or changed its independent profile")
            time.sleep(0.02)

    try:
        require(observer.jobs(state) == {}, "private lifecycle namespace was not empty")
        wire = start_session("mcp-first")
        for case, arguments, restart in (
            ("public-cancel", {"section": "manifest"}, False),
            ("public-status-cancel-after-mcp-crash", {"section": "language", "language_schema": "private-lifecycle-fixture"}, True),
        ):
            accepted = body(call("hia_describe", arguments))
            require(accepted.get("contract_version") == "hepta.hia.agent-native.v1"
                    and accepted.get("status") == "accepted", "original public HIA route did not accept a real private job")
            operation = accepted["operation"]
            report["accepted_operations"].append({"case": case, "operation": operation, "arguments": arguments})
            require(operation.get("host") == "rog" and operation.get("report_artifact") is None,
                    "accepted operation has an unexpected authority or completed artifact")
            now = observer.jobs(state)
            added = set(now) - set(known_jobs)
            require(added == {operation["job_id"] + ".json"}
                    and all(now.get(key) == value for key, value in known_jobs.items()),
                    "original public request did not publish exactly one attributable new job")
            known_jobs = now
            binding, descriptors = bind_job(state, operation, remote_jobs, workload, arguments,
                                            controller, selected_manifest)
            active_descriptors.extend(descriptors)
            row = {"case": case, "operation": operation, "binding": binding, "accepted": accepted,
                   "published_jobs": known_jobs, "passed": False, "mismatch_refusals": []}
            report["cases"].append(row)
            status = body(call("hia_job_status_v1", {"tool": "hia_describe", "arguments": arguments,
                                                    "operation": operation}))
            require(status.get("contract_version") == CONTRACT and status.get("operation") == operation
                    and status.get("status") == "completed" and status.get("result", {}).get("action") == "status"
                    and status.get("result", {}).get("terminal_publication_confirmed") is False
                    and all(live(fd) for fd in descriptors), "public running status changed the original live job")
            same_inventory()
            row["initial_status"] = status
            for key, changed in (("job_id", "unrelated-private-job"), ("host", "unrelated-host"),
                                 ("request_sha256", "0" * 64)):
                altered = {**operation, key: changed}
                refused = body(call("hia_job_cancel_v1", {"tool": "hia_describe", "arguments": arguments,
                                                          "operation": altered}))
                require(refused.get("contract_version") == CONTRACT
                        and refused.get("status") == "rejected"
                        and refused.get("error", {}).get("code") == "HIA_JOB_OPERATION_MISMATCH"
                        and refused.get("error", {}).get("automatic_operation_retry") is False
                        and all(live(fd) for fd in descriptors), "mismatched public cancellation reached the live job")
                same_inventory()
                row["mismatch_refusals"].append({"field": key, "response": refused, "original_processes_live": True})
            if restart:
                row["mcp_crash"] = crash_owned_mcp(wire)
                wire = None
                require(all(live(fd) for fd in descriptors), "private MCP crash terminated the durable job")
                same_inventory()
                audit_owner = None
                wire = start_session("mcp-restarted")
                recovered = body(call("hia_job_status_v1", {"tool": "hia_describe", "arguments": arguments,
                                                           "operation": operation}))
                require(recovered.get("contract_version") == CONTRACT and recovered.get("operation") == operation
                        and recovered.get("status") == "completed" and recovered.get("result", {}).get("action") == "status"
                        and recovered.get("result", {}).get("terminal_publication_confirmed") is False
                        and all(live(fd) for fd in descriptors), "restarted public owner did not recover the same live job")
                same_inventory()
                row["recovered_status"] = recovered
            cancel_window = [time.time_ns() // 1_000_000, None]
            cancellation = body(call("hia_job_cancel_v1", {"tool": "hia_describe", "arguments": arguments,
                                                          "operation": operation}))
            cancel_window[1] = (time.time_ns() + 999_999) // 1_000_000
            result = cancellation.get("result", {})
            require(cancellation.get("contract_version") == CONTRACT and cancellation.get("operation") == operation
                    and cancellation.get("status") == "completed"
                    and result.get("action") == "cancel" and result.get("termination_confirmed") is False
                    and result.get("terminal_publication_confirmed") is False,
                    "public cancellation acknowledgement improperly claimed confirmed termination")
            ack = result.get("native_cancel_ack", {})
            require(ack.get("job_id") == operation["job_id"] and ack.get("atomic_identity") is True
                    and ack.get("supervisor_pid") == binding["supervisor"]["pid"]
                    and ack.get("termination_confirmed") is False, "real native cancellation ACK does not name the captured supervisor")
            same_inventory()
            row["cancel_ack"] = cancellation
            row["cancel_window_unix_ms"] = cancel_window
            row["terminal_observations"], row["independent_terminal_evidence"] = terminal(
                arguments, operation, descriptors, binding, cancel_window)
            row["actual_history_and_archive"] = audit_views()
            row["passed"] = True
            print(json.dumps({"case": case, "passed": True, "job_id": operation["job_id"]}), flush=True)
            for descriptor in descriptors:
                os.close(descriptor)
                active_descriptors.remove(descriptor)
        require(len(known_jobs) == 2 and pin(config_path) == config_pin and pin(workload) == workload_pin,
                "private lifecycle inputs or exact published inventory changed")
        report["final_jobs"] = known_jobs
        report["mcp_sessions"].append(wire.close())
        wire = None
        same_inventory()
        report["passed"] = True
        return report
    finally:
        try:
            report["finally_observed_jobs"] = observer.jobs(state)
        except Exception as exc:
            report["finally_inventory_error"] = str(exc)
        if wire is not None:
            try:
                report["mcp_sessions"].append(wire.close())
            except Exception as exc:
                report["cleanup"].append({"scope": "private MCP only", "error": str(exc)})
        for descriptor in active_descriptors:
            if live(descriptor):
                signal.pidfd_send_signal(descriptor, signal.SIGTERM)
                report["cleanup"].append({"signal": "SIGTERM", "scope": "previously proved owned QA job pidfd",
                                          "termination_confirmed": False})
            os.close(descriptor)
        (output / "lifecycle.json").write_bytes(observer.encode(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admission-observer", type=Path, required=True)
    parser.add_argument("--admission-observer-sha256", required=True)
    parser.add_argument("--admission-output", type=Path, required=True)
    parser.add_argument("--ssh-target", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
            "public lifecycle requires Python -I -B")
    os.umask(0o022)
    require(args.output.is_absolute() and args.output.parent.resolve() == args.output.parent,
            "private lifecycle output parent must be canonical")
    args.output.mkdir(mode=0o700)
    cache = args.output / "empty-import-cache"
    cache.mkdir(mode=0o700)
    sys.pycache_prefix = str(cache)
    report = {"schema": "hepta.hia.job-control-public-lifecycle-observer.v1", "status": "HOLD",
              "whole_cold_qualified": False, "installed_worker_claimed": False,
              "automatic_retry": False, "source_observer": pin(Path(__file__))}
    started = time.monotonic()
    try:
        observer = load_observer(args.admission_observer, args.admission_observer_sha256)
        admission_path = args.admission_output / "report.json"
        admission, admission_pin, _ = read_json(admission_path)
        require(admission["status"] == "PUBLIC_ADMISSION_COMPONENT_PASS", "selected profile has not passed its actual admission controls")
        controller = args.admission_output / "package/controller"
        for relative, expected in admission["controller_files"].items():
            require(pin(args.admission_output / "package" / relative) == expected,
                    "selected role bytes differ before lifecycle execution")
        report.update(admission_report=admission_pin, selected_roles=admission["controller_files"],
                      selected_config_scope="private QA workload; no installed HIA Worker")
        lifecycle = execute(observer, controller, args.ssh_target, args.output)
        require(lifecycle["passed"], "public lifecycle controls did not complete")
        require(pin(admission_path) == admission_pin, "selected admission record changed")
        for relative, expected in admission["controller_files"].items():
            require(pin(args.admission_output / "package" / relative) == expected,
                    "selected role bytes changed after lifecycle execution")
        report["status"] = "PUBLIC_DURABLE_JOB_CONTROL_COMPONENT_PASS"
    except Exception as exc:
        report["error"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    finally:
        report["seconds"] = time.monotonic() - started
        (args.output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        print(json.dumps({"status": report["status"], "seconds": report["seconds"],
                          "error": report.get("error", {}).get("message")}), flush=True)
    return 0 if report["status"] == "PUBLIC_DURABLE_JOB_CONTROL_COMPONENT_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
