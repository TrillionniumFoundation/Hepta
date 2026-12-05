"""Run one protocol connection beneath the unchanged original process owner.

This entry point does not own or extend a deadline. It validates its live parent
request, reads captured sources, starts one native client and never resends a
partially written request. Raw configuration and client stderr are hashed, not
published. Every original token notification is retained as original text.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import selectors
import stat
import subprocess
import sys
import time
import traceback
import types

OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
SCHEMA = "hepta.hia.maintenance-app-server-driver.v1"


def require(ok, reason):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_APP_SERVER_DRIVER: " + reason)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def physical(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size,
            str(value.st_mtime_ns), str(value.st_ctime_ns)]


def read_fixed(path, maximum):
    path = Path(path)
    require(path.is_absolute(), "absolute fixed input")
    for parent in path.parents:
        require(stat.S_ISDIR(parent.lstat().st_mode), "canonical fixed input parents")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= maximum, "bounded regular single-link fixed input")
        chunks, count = [], 0
        while True:
            block = os.read(fd, 1 << 20)
            if not block:
                break
            count += len(block)
            require(count <= maximum, "fixed input extent changed")
            chunks.append(block)
        raw = b"".join(chunks)
        require(physical(before) == physical(os.fstat(fd)) == physical(path.lstat()),
                "physical input changed")
        return raw, physical(before)
    finally:
        os.close(fd)


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def nonfinite(_value):
        raise ValueError("nonfinite JSON")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)


def identify_fixed(path, maximum):
    """Hash the complete native executable with bounded memory, without copying it."""
    path = Path(path)
    require(path.is_absolute(), "absolute fixed executable")
    for parent in path.parents:
        require(stat.S_ISDIR(parent.lstat().st_mode), "canonical executable parents")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 < before.st_size <= maximum, "bounded regular single-link executable")
        digest, count = sha256(), 0
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            count += len(chunk)
            require(count <= maximum, "executable extent changed")
            digest.update(chunk)
        require(physical(before) == physical(os.fstat(fd)) == physical(path.lstat())
                and count == before.st_size, "physical executable changed")
        return {"bytes": count, "sha256": digest.hexdigest()}, physical(before)
    finally:
        os.close(fd)


def main(request_path, owner_request_path):
    started = time.monotonic_ns()
    report = {"schema": SCHEMA, "passed": False, "client_launches": 0,
              "wire_requests": [], "raw_client_config_retained": False,
              "raw_client_stderr_retained": False, "credential_files_read": False,
              "credential_files_copied": False, "home_changed": False}
    process, conversation = None, None
    selector = selectors.DefaultSelector()
    active, queue = {}, []
    pending = b""
    stream_hashes = {name: sha256() for name in ("stdout", "stderr")}
    stream_sizes = {name: 0 for name in stream_hashes}
    parse_enabled = True
    request_raw, owner_raw = b"", b""
    private_wire_fd = None
    private_wire_hash, private_wire_size, private_wire_lines = sha256(), 0, 0

    def close_stdin():
        queue.clear()
        if process is not None and process.stdin is not None and not process.stdin.closed:
            try:
                selector.unregister(process.stdin)
            except KeyError:
                pass
            try:
                process.stdin.close()
            except BrokenPipeError:
                pass

    def enqueue(rows):
        for row in rows:
            raw = protocol.wire(row)
            record = {"method": row["method"], "id": row.get("id"), "pin": pin(raw),
                      "written_bytes": 0, "complete": False}
            report["wire_requests"].append(record)
            queue.append([raw, 0, record])
        if queue:
            try:
                selector.register(process.stdin, selectors.EVENT_WRITE, "stdin")
            except KeyError:
                pass

    try:
        request_raw, request_physical = read_fixed(request_path, 1 << 20)
        owner_raw, owner_physical = read_fixed(owner_request_path, 1 << 20)
        cfg, owner = strict_json(request_raw), strict_json(owner_raw)
        require(cfg.get("schema") == SCHEMA and owner["schema"] == "hepta.hia.selfhost-process-owner.v1"
                and owner["implementation_sha256"] == OWNER_SHA256
                and type(owner["qualification_seconds"]) in (int, float)
                and 0 < owner["qualification_seconds"] <= 180 and owner["cleanup_seconds"] == 3,
                "unchanged original bounded process owner")
        deadline = owner["deadline_ns"]
        require(type(deadline) is int and owner["started_ns"] <= started < deadline
                and cfg["invocation_started_ns"] <= owner["started_ns"]
                and deadline + 3_000_000_000 <= cfg["invocation_deadline_ns"],
                "owner and cleanup must fit original remaining allowance")
        parent = Path("/proc/" + str(os.getppid()) + "/cmdline").read_bytes().rstrip(b"\0").split(b"\0")
        require(parent[-4:] == [b"--request", os.fsencode(owner_request_path), b"--request-sha256",
                               sha256(owner_raw).hexdigest().encode()], "live original owner parent")
        own_raw, own_physical = read_fixed(Path(__file__).absolute(), 1 << 20)
        require(pin(own_raw) == cfg["driver_pin"], "complete captured driver identity")
        captures = {}
        package = types.ModuleType("tools")
        package.__path__ = []
        sys.modules["tools"] = package
        for key, name in (("profile", "hia_maintenance_client_configuration"),
                          ("protocol", "hia_maintenance_app_server_protocol")):
            descriptor = cfg[key]
            raw, stamp = read_fixed(descriptor["path"], 1 << 20)
            require(pin(raw) == descriptor["pin"], "complete captured source identity")
            captures[key] = (descriptor["path"], raw, stamp)
            module = types.ModuleType("tools." + name)
            module.__file__ = descriptor["path"]
            sys.modules[module.__name__] = module
            setattr(package, name, module)
            exec(compile(raw, descriptor["path"], "exec"), module.__dict__)
        profile = sys.modules["tools.hia_maintenance_client_configuration"]
        protocol = sys.modules["tools.hia_maintenance_app_server_protocol"]
        native_pin, native_physical = identify_fixed(cfg["binary"]["path"], 300_000_000)
        require(native_pin == cfg["binary"]["pin"], "complete native client identity")
        require(time.monotonic_ns() < deadline, "remaining original deadline exhausted before client")
        conversation = protocol.Conversation(model=cfg["model"], cwd=cfg["cwd"],
            prompt=cfg["prompt"].encode(), response_schema=cfg["response_schema"],
            disabled_mcp_servers=cfg.get("disabled_mcp_servers", []))
        argv = profile.configuration_command(cfg["binary"]["path"], cfg["model"], cfg["output"],
            disabled_mcp_servers=cfg.get("disabled_mcp_servers", []))
        report["argv"] = argv
        private_wire_path = Path(cfg["output"]) / "post-configuration-wire.jsonl"
        private_wire_fd = os.open(private_wire_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                                  | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        os.fchmod(private_wire_fd, 0o600)
        process = subprocess.Popen(argv, cwd=cfg["cwd"], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        report["client_launches"] = 1
        report["client_pid"] = process.pid
        for name in ("stdin", "stdout", "stderr"):
            pipe = getattr(process, name)
            os.set_blocking(pipe.fileno(), False)
            if name != "stdin":
                selector.register(pipe, selectors.EVENT_READ, name)
                active[name] = pipe
        enqueue([conversation.start()])
        while active:
            remaining = (deadline - time.monotonic_ns()) / 1e9
            require(remaining > 0, "original remaining provider deadline exhausted")
            for key, _events in selector.select(min(.1, remaining)):
                name = key.data
                if name == "stdin":
                    if not queue or process.stdin.closed:
                        continue
                    raw, offset, record = queue[0]
                    try:
                        size = os.write(key.fileobj.fileno(), raw[offset:offset + 65536])
                    except BlockingIOError:
                        continue
                    require(size > 0, "partial original request write; never resend")
                    offset += size
                    queue[0][1] = offset
                    record["written_bytes"] = offset
                    record["complete"] = offset == len(raw)
                    if record["complete"]:
                        queue.pop(0)
                    if not queue:
                        selector.unregister(process.stdin)
                    continue
                try:
                    chunk = os.read(key.fileobj.fileno(), 65536)
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    active.pop(name)
                    continue
                stream_hashes[name].update(chunk)
                stream_sizes[name] += len(chunk)
                maximum = 16 << 20 if name == "stdout" else 4 << 20
                if stream_sizes[name] > maximum:
                    report["stream_limit_exceeded"] = name
                    conversation.failure = conversation.failure or "original stream bound exceeded"
                    parse_enabled = False
                    pending = b""
                    close_stdin()
                if name != "stdout" or not parse_enabled:
                    continue
                pending += chunk
                if len(pending) > 2 << 20:
                    conversation.failure = conversation.failure or "original line buffer bound exceeded"
                    parse_enabled = False
                    pending = b""
                    close_stdin()
                    continue
                while b"\n" in pending:
                    line, pending = pending.split(b"\n", 1)
                    original = line + b"\n"
                    if conversation.configuration is not None:
                        # Exclude the configuration response itself and all
                        # pre-configuration traffic. Preserve subsequent raw
                        # protocol evidence privately for an independent reader.
                        view = memoryview(original)
                        while view:
                            written = os.write(private_wire_fd, view)
                            require(written > 0, "short private protocol journal write")
                            view = view[written:]
                        private_wire_hash.update(original)
                        private_wire_size += len(original)
                        private_wire_lines += 1
                    if conversation.failure:
                        conversation.retain_after_failure(original)
                        continue
                    try:
                        enqueue(conversation.receive(original))
                    except (ValueError, TypeError, UnicodeError, RecursionError):
                        close_stdin()
                    if conversation.turn_completed is not None and conversation.turn_response:
                        close_stdin()
        close_stdin()
        remaining = (deadline - time.monotonic_ns()) / 1e9
        require(remaining > 0, "original deadline exhausted before native wait")
        process.wait(timeout=remaining)
        require(read_fixed(request_path, 1 << 20) == (request_raw, request_physical)
                and read_fixed(owner_request_path, 1 << 20) == (owner_raw, owner_physical),
                "original requests changed")
        require(read_fixed(Path(__file__).absolute(), 1 << 20) == (own_raw, own_physical),
                "captured driver changed")
        for path, raw, stamp in captures.values():
            require(read_fixed(path, 1 << 20) == (raw, stamp), "captured source changed")
        native_pin, stamp = identify_fixed(cfg["binary"]["path"], 300_000_000)
        require(stamp == native_physical and native_pin == cfg["binary"]["pin"],
                "native client changed")
        report["fixed_inputs_before_after_equal"] = True
        report["streams_complete"] = not active and not pending and parse_enabled
        report["protocol"] = conversation.result(stream_complete=report["streams_complete"])
        report["passed"] = process.returncode == 0 and report["protocol"]["stream_valid"]
    except BaseException as error:
        report["error"] = {"type": type(error).__name__,
            "frames": [{"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
                       for frame in traceback.extract_tb(error.__traceback__)]}
        if type(error) is ValueError:
            report["validation_error"] = str(error)
    finally:
        close_stdin()
        if process is not None:
            report["client_returncode_observed"] = process.poll()
            for name in ("stdout", "stderr"):
                getattr(process, name).close()
        selector.close()
        if private_wire_fd is not None:
            try:
                os.fsync(private_wire_fd)
            except OSError as error:
                report["passed"] = False
                report["private_wire_flush_error"] = type(error).__name__
            finally:
                os.close(private_wire_fd)
            report["private_post_configuration_wire"] = {
                "path": str(private_wire_path), "bytes": private_wire_size,
                "sha256": private_wire_hash.hexdigest(), "lines": private_wire_lines,
                "complete_received_suffix": not active and not pending and parse_enabled,
                "contains_initial_configuration_response": False, "published_raw": False}
        if conversation is not None and "protocol" not in report:
            report["protocol"] = conversation.result(stream_complete=False)
        if conversation is not None and conversation.private_mcp_names is not None:
            # Only validated names are saved privately. Configuration values,
            # environment entries and credentials never enter this file.
            names_raw = protocol.wire({"schema": "hepta.private-observed-mcp-names.v1",
                                      "names": conversation.private_mcp_names})
            names_path = Path(cfg["output"]) / "observed-mcp-names.json"
            fd = os.open(names_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            try:
                view = memoryview(names_raw)
                while view:
                    count = os.write(fd, view)
                    require(count > 0, "short private names evidence write")
                    view = view[count:]
                os.fsync(fd)
            finally:
                os.close(fd)
            report["private_mcp_names_file"] = {"path": str(names_path), "pin": pin(names_raw)}
        report["original_stream_pins"] = {name: {"bytes": stream_sizes[name],
            "sha256": stream_hashes[name].hexdigest()} for name in stream_hashes}
        report["remaining_stream_names"] = sorted(active)
        report["pending_line_pin"] = pin(pending)
        report["request_pin"], report["owner_request_pin"] = pin(request_raw), pin(owner_raw)
        report["elapsed_ns"] = str(time.monotonic_ns() - started)
        print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
