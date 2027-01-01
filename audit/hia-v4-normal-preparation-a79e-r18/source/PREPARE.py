#!/usr/bin/env python3
"""Create independent normal Git inputs; never execute a project or V4 owner.

Two explicit metadata phases export real Git objects on the donor host and
import those unchanged objects on the destination host. The final identities
and the published external carrier must all be bound before either phase.
Each invocation retains a 180 second work deadline, 3 second child cleanup,
and an externally supplied 240 second transport bound. No security-policy,
namespace, installation, Cargo build, SSH fixture or device operation exists.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import signal
import stat
import subprocess
import sys
import time
import traceback

SCHEMA = "hepta.audit.v4-normal-input-preparation.v1"
SECONDS, CLEANUP_SECONDS, OUTER_SECONDS = 180, 3, 240
ROLES = ("Core", "Runtime", "Carrier")
NAMES = {"Core": "ordinary-core", "Runtime": "ordinary-runtime", "Carrier": "transport-core"}
ORIGINS = {"Core": "https://github.com/TrillionniumFoundation/Hepta.git",
           "Runtime": "https://github.com/TrillionniumFoundation/hepta-runtime.git",
           "Carrier": "https://github.com/TrillionniumFoundation/Hepta.git"}
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
MAX_FILE = 3 << 30
MAX_RECORDS = 500000


def need(condition, message):
    if not condition:
        raise ValueError(message)


def exact(value, fields, message):
    need(type(value) is dict and set(value) == set(fields), message)


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def document(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def native(info):
    return {name: getattr(info, name) for name in FIELDS}


def hexadecimal(value, length):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(length) + "}", value) is not None


def pin_shape(value):
    exact(value, {"bytes", "sha256"}, "two-field full-byte pin required")
    need(type(value["bytes"]) is int and 0 <= value["bytes"] <= MAX_FILE
         and hexadecimal(value["sha256"], 64), "invalid full-byte pin")


def ref_shape(value):
    exact(value, {"path", "bytes", "sha256"}, "three-field input reference required")
    canonical(value["path"], existing=False)
    pin_shape({key: value[key] for key in ("bytes", "sha256")})


def canonical(value, *, existing=True, fresh=False):
    need(type(value) is str and "\0" not in value, "explicit path string required")
    path = Path(value)
    need(path.is_absolute() and str(path) == value and path.resolve(strict=existing) == path,
         "canonical absolute path required: " + value)
    if fresh:
        need(not path.exists() and not path.is_symlink()
             and path.parent.resolve(strict=True) == path.parent and path.parent.is_dir(),
             "create-only path or parent differs: " + value)
    return path


def relative(value):
    need(type(value) is str and value and value.isascii() and "\0" not in value
         and not value.startswith("/")
         and all(part not in ("", ".", "..", ".git") for part in value.split("/")),
         "closed relative source path required")
    return value


def identity_shape(value):
    exact(value, {"commit", "tree", "parents", "raw", "rows", "files", "bytes"},
          "complete actual ordinary identity required")
    need(hexadecimal(value["commit"], 40) and hexadecimal(value["tree"], 40)
         and type(value["parents"]) is list and 1 <= len(value["parents"]) <= 4
         and all(hexadecimal(x, 40) for x in value["parents"])
         and len(set(value["parents"])) == len(value["parents"]),
         "actual commit/tree/ordered parents required")
    pin_shape(value["raw"])
    ref_shape(value["rows"])
    need(type(value["files"]) is int and 0 < value["files"] <= 65536
         and type(value["bytes"]) is int and 0 < value["bytes"] <= 16 << 30,
         "complete ordinary source counts required")


def same_identity(left, right):
    """Only the transport location of the published row file may change."""
    identity_shape(left)
    identity_shape(right)
    def logical(value):
        return {**value, "rows": {key:value["rows"][key] for key in ("bytes","sha256")}}
    return logical(left) == logical(right)


def mcp_document(raw):
    value = document(raw)
    need(type(value) is dict and value.get("isError") is not True, "successful original MCP envelope required")
    if type(value.get("structuredContent")) is dict:
        return value["structuredContent"]
    contents = value.get("content")
    need(type(contents) is list and len(contents) == 1 and contents[0].get("type") == "text",
         "one complete original MCP JSON payload required")
    return document(contents[0]["text"].encode())


def export_process(session, selection, report, terminal_raw):
    process = selection["process"]
    originals = {name:session.read_ref("EXPORT_PROCESS."+name, reference)
                 for name,reference in process.items()}
    request = document(originals["request"])
    started, status = mcp_document(originals["start"]), mcp_document(originals["status"])
    exact(request, {"host","executable","args","cwd","env","stdin","timeout_seconds","idempotency_key"},
          "complete actual export H request required")
    job = started.get("job")
    need(type(job) is dict and status.get("job_id") == job.get("id") and bool(job.get("id"))
         and job.get("launch_error") is None and job.get("idempotency_key") == request["idempotency_key"]
         and all(job.get(key) == request[key] for key in ("host","executable","args","cwd")),
         "actual export request/start/status relationship differs")
    need(status.get("state") == "succeeded" and status.get("exit_code") == 0
         and status.get("timed_out") is False and status.get("cancelled") is False
         and status.get("output_complete") is True and status.get("output_durable") is True
         and status.get("terminal_publication_confirmed") is True,
         "actual export process is failed, late, incomplete or unknown")
    need(request["timeout_seconds"] == OUTER_SECONDS and request["host"] == "ai395"
         and type(request["stdin"]) is str
         and pin(request["stdin"].encode()) == {key:report["input"][key] for key in ("bytes","sha256")},
         "actual export request input or original transport budget differs")
    value = document(request["stdin"].encode())
    need(value["schema"] == SCHEMA and value["ready"] is True and value["phase"] == "export"
         and request["executable"] == value["execution"]["python"]
         and request["args"] == ["-I","-B",value["implementation"]["path"]]
         and report["input"]["path"] == str(Path(value["root"])/"INPUT.json")
         and all(same_identity(value["final"][role],session.value["final"][role]) for role in ROLES),
         "actual export invocation does not bind this selected tuple")
    need(originals["stdout"] == terminal_raw and originals["stderr"] == b"",
         "complete actual export process streams differ from terminal publication")
    for name in ("stdout","stderr"):
        count = len(originals[name])
        need(status["log_bytes"][name] == {"seen":count,"stored":count}
             and status["log_synced"][name] is True and status["log_truncated"][name] is False
             and status["log_errors"][name] is None, "original export stream is not complete and durable")
    return {"job_id":job["id"],"idempotency_key":request["idempotency_key"],"actual_returncode":0,
            "originals":process}


def validate_input(value):
    exact(value, {"schema", "ready", "phase", "root", "execution", "implementation",
                  "final", "donors", "export", "minimum_available_bytes"}, "closed preparation input required")
    need(value["schema"] == SCHEMA and value["ready"] is True
         and value["phase"] in ("export", "import", "inbox"), "unbound preparation is not executable")
    canonical(value["root"], existing=False, fresh=True)
    exact(value["execution"], {"host", "home", "python", "python_prefix", "python_pin",
                               "git", "loader", "dependencies"}, "closed metadata tool selection required")
    execution = value["execution"]
    need(execution["host"] in ("ai395", "pocket4"), "explicit configured preparation host required")
    for key in ("home", "python", "python_prefix", "git", "loader"):
        need(type(execution[key]) is str and Path(execution[key]).is_absolute(), "absolute selected tool path required")
    pin_shape(execution["python_pin"])
    need(execution["git"] == "/usr/bin/git" and execution["loader"] == "/lib64/ld-linux-x86-64.so.2",
         "original Git and loader locations required")
    dependencies = {"setuptools": "78.1.1", "wheel": "0.46.3",
                    "z3-solver": "4.15.4.0", "jsonschema": "4.26.0"}
    if value["phase"] == "export":
        dependencies["PyYAML"] = "6.0.3"
    need(execution["dependencies"] == dependencies,
         "fixed metadata dependencies required")
    ref_shape(value["implementation"])
    exact(value["final"], ROLES, "all three published ordinary identities required")
    for role in ROLES:
        identity_shape(value["final"][role])
    need(type(value["minimum_available_bytes"]) is int
         and value["minimum_available_bytes"] >= 2 << 30, "explicit minimum new storage required")
    if value["phase"] == "export":
        need(value["export"] is None, "export phase cannot inherit an import report")
        exact(value["donors"], ROLES, "three actual final read-only donors required")
        for role, donor in value["donors"].items():
            exact(donor, {"path", "identity"}, "complete read-only donor selection required")
            canonical(donor["path"])
            identity_shape(donor["identity"])
            need(same_identity(donor["identity"], value["final"][role]),
                 "actual final donor identity required before local clone: " + role)
    elif value["phase"] == "import":
        need(value["donors"] is None, "import cannot contact or modify a donor")
        exact(value["export"], {"manifest", "report", "final", "process", "files"}, "actual successful export originals required")
        exact(value["export"]["process"], {"request","start","status","stdout","stderr"},
              "actual complete export process originals required")
        for reference in value["export"]["process"].values():
            ref_shape(reference)
        for key in ("manifest", "report", "final"):
            ref_shape(value["export"][key])
        names = {role + suffix for role in ROLES for suffix in
                 (".pack", ".objects.txt", ".rows.json", ".commit.raw", ".shallow")}
        exact(value["export"]["files"], names, "complete transferred object package required")
        for reference in value["export"]["files"].values():
            ref_shape(reference)
    else:
        need(value["donors"] is None and value["export"] is None,
             "inbox creation cannot read a donor or inherit an export")
    return value


class Session:
    def __init__(self, value, raw_input):
        self.value = value
        self.start = time.monotonic_ns()
        self.deadline = self.start + SECONDS * 1000000000
        self.root = canonical(value["root"], existing=False, fresh=True)
        os.umask(0o077)
        self.root.mkdir(mode=0o700)
        self.evidence = self.root / "metadata"
        self.evidence.mkdir(mode=0o700)
        self.tmp = self.root / "tmp"
        self.tmp.mkdir(mode=0o700)
        self.domains = {}
        self.mappings = None
        self.report = {"schema": SCHEMA, "status": "FAIL", "phase": value["phase"],
            "seconds": SECONDS, "cleanup_seconds": CLEANUP_SECONDS, "outer_seconds": OUTER_SECONDS,
            "started_ns": self.start, "deadline_ns": self.deadline, "actual_pid": os.getpid(),
            "actual_parent_pid": os.getppid(), "host_observation": list(os.uname()),
            "actual_final_identities": value["final"], "commands": [], "domains": {},
            "closure": [], "error": None, "product_executions": 0,
            "existing_source_ref_changes": 0, "donor_mutations": 0, "sdk_device_operations": 0,
            "security_policy_operations": 0, "qualification_inherited": False,
            "ordinary_sources_qualified": False, "installed": False, "worker": False,
            "business_mcp": False, "release": False}
        self.env = {"HOME": value["execution"]["home"], "PATH": "/usr/bin:/bin",
            "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC", "TMPDIR": str(self.tmp),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}
        self.report["input"] = self.save(self.root / "INPUT.json", raw_input)
        self.capture("INPUT", self.root / "INPUT.json", single=True)

    def tick(self):
        need(time.monotonic_ns() < self.deadline, "complete metadata deadline expired")

    def save(self, path, raw, mode=0o600):
        need(path.parent.resolve(strict=True) == path.parent and not path.exists()
             and not path.is_symlink(), "create-only evidence required")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
        try:
            view = memoryview(raw)
            while view:
                n = os.write(fd, view)
                need(n > 0, "incomplete evidence write")
                view = view[n:]
            os.fsync(fd)
        finally:
            os.close(fd)
        need(path.read_bytes() == raw, "complete evidence readback differs")
        return {"path": str(path), **pin(raw)}

    def regular(self, path, *, contents=False, maximum=MAX_FILE, tool=False):
        self.tick()
        info = path.lstat()
        need(stat.S_ISREG(info.st_mode) and (info.st_nlink >= 1 if tool else info.st_nlink == 1)
             and info.st_uid in (0, os.geteuid()) and not info.st_mode & 0o7022
             and 0 <= info.st_size <= maximum, "ordinary complete " + ("tool" if tool else "single-link") + " file required: " + str(path))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
        parts = []
        try:
            need(native(os.fstat(fd)) == native(info), "opened physical identity changed")
            sha = hashlib.sha256()
            blob = hashlib.sha1(b"blob " + str(info.st_size).encode() + b"\0")
            count = 0
            while count < info.st_size:
                self.tick()
                chunk = os.read(fd, min(1 << 20, info.st_size - count))
                need(bool(chunk), "file truncated during complete read")
                sha.update(chunk)
                blob.update(chunk)
                count += len(chunk)
                if contents:
                    parts.append(chunk)
            need(not os.read(fd, 1) and native(os.fstat(fd)) == native(path.lstat()) == native(info),
                 "complete file/native9 changed during read")
            result = {"kind": "file", "path": str(path), "bytes": count,
                      "sha256": sha.hexdigest(), "git_blob": blob.hexdigest(), "native9": native(info)}
            return (result, b"".join(parts)) if contents else result
        finally:
            os.close(fd)

    def item(self, path, *, tool=False):
        self.tick()
        info = path.lstat()
        if stat.S_ISREG(info.st_mode):
            return self.regular(path, tool=True) if tool else self.regular(path)
        if stat.S_ISLNK(info.st_mode):
            target = os.readlink(path)
            resolved = path.resolve(strict=True)
            result = {"kind": "symlink", "path": str(path), "target": target,
                      "resolved": str(resolved), "native9": native(info)}
            result["target_identity"] = (self.regular(resolved, tool=True) if tool else self.regular(resolved)) if resolved.is_file() else native(resolved.stat())
            need(os.readlink(path) == target and native(path.lstat()) == native(info), "alias changed during read")
            return result
        need(stat.S_ISDIR(info.st_mode) and info.st_uid in (0, os.geteuid())
             and not info.st_mode & 0o7022, "ordinary directory required")
        return {"kind": "directory", "path": str(path), "native9": native(info)}

    def snapshot(self, path, skip_git, target):
        canonical(str(path))
        def visit(current):
            self.tick()
            need(len(target) < MAX_RECORDS, "complete domain record bound exceeded")
            target.append(self.item(current))
            for child in sorted(current.iterdir(), key=lambda p: p.name):
                if skip_git and child == path / ".git":
                    continue
                if stat.S_ISDIR(child.lstat().st_mode):
                    visit(child)
                else:
                    need(len(target) < MAX_RECORDS, "complete domain record bound exceeded")
                    target.append(self.item(child))
        visit(path)
        return target

    def capture(self, name, path, *, single=False, skip_git=False, tool=False):
        need(type(tool) is bool and (not tool or (single and not skip_git)), "explicit single tool domain required")
        need(name not in self.domains and re.fullmatch(r"[A-Za-z0-9_.-]+", name), "unique domain required")
        domain = {"path": str(path), "single": single, "skip_git": skip_git,
                  "before": None, "partial": []}
        if tool:
            domain["tool"] = True
        self.domains[name] = domain  # Register before the first possible partial read.
        try:
            if single:
                domain["partial"].append(self.item(path, tool=True) if tool else self.item(path))
            else:
                self.snapshot(path, skip_git, domain["partial"])
            domain["before"] = domain["partial"]
        finally:
            suffix = ".BEFORE.json" if domain["before"] is not None else ".BEFORE_PARTIAL.json"
            domain["before_ref"] = self.save(self.evidence / (name + suffix), wire(domain["partial"]))
        return domain["before"]

    def read_ref(self, name, reference, maximum=16 << 20):
        ref_shape(reference)
        path = canonical(reference["path"])
        before = self.capture(name, path, single=True)[0]
        record, raw = self.regular(path, contents=True, maximum=maximum)
        need(record == before and pin(raw) == {k: reference[k] for k in ("bytes", "sha256")},
             "complete selected input pin differs: " + name)
        return raw

    def command(self, label, argv, *, cwd=None, maximum=120, stdin_path=None, large=False):
        self.tick()
        need(re.fullmatch(r"[A-Za-z0-9_.-]+", label) and type(argv) is list
             and all(type(x) is str and "\0" not in x for x in argv), "explicit command argv required")
        command_deadline = min(self.deadline, time.monotonic_ns() + maximum * 1000000000)
        request = {"argv": argv, "cwd": str(cwd or self.root), "environment": self.env,
                   "started_ns": time.monotonic_ns(), "deadline_ns": command_deadline,
                   "owner_deadline_ns": self.deadline, "maximum_seconds": maximum,
                   "cleanup_seconds": CLEANUP_SECONDS, "stdin": None}
        if stdin_path is not None:
            request["stdin"] = self.regular(stdin_path)
        self.save(self.evidence / (label + ".REQUEST.json"), wire(request))
        result = {**request, "returncode": None, "timed_out": False, "error": None,
                  "cleanup_errors": [], "ECHILD": False, "original_group_absent": False}
        process = None
        stdout = self.evidence / (label + ".stdout")
        stderr = self.evidence / (label + ".stderr")
        stream_in = None
        cleanup_deadline = None

        def cleanup_live_child():
            nonlocal cleanup_deadline
            if cleanup_deadline is None:
                cleanup_deadline = time.monotonic_ns() + CLEANUP_SECONDS * 1000000000
                result["cleanup_deadline_ns"] = cleanup_deadline
            need(time.monotonic_ns() < cleanup_deadline, "original cleanup deadline expired")
            need(os.getpgid(process.pid) == process.pid, "live owned child group differs")
            os.killpg(process.pid, signal.SIGKILL)
            remaining = (cleanup_deadline-time.monotonic_ns())/1e9
            need(remaining > 0, "original cleanup deadline expired after signal")
            process.wait(timeout=remaining)

        try:
            if stdin_path is not None:
                stream_in = stdin_path.open("rb")
                need(native(os.fstat(stream_in.fileno())) == request["stdin"]["native9"], "command input changed")
            with stdout.open("xb") as out, stderr.open("xb") as err:
                process = subprocess.Popen(argv, cwd=cwd or self.root, env=self.env,
                    stdin=stream_in if stream_in is not None else subprocess.DEVNULL,
                    stdout=out, stderr=err, start_new_session=True)
                result.update(pid=process.pid, parent_pid=os.getpid())
                try:
                    process.wait(timeout=max(0.001, (command_deadline-time.monotonic_ns())/1e9))
                except subprocess.TimeoutExpired:
                    result["timed_out"] = True
                    if process.poll() is None:
                        cleanup_live_child()
                result["returncode"] = process.returncode
        except BaseException as error:
            result["error"] = repr(error)
        finally:
            if stream_in is not None:
                try:
                    need(native(os.fstat(stream_in.fileno())) == request["stdin"]["native9"]
                         and self.regular(stdin_path) == request["stdin"], "command input tail differs")
                except BaseException as error:
                    result["cleanup_errors"].append({"stdin": repr(error)})
                stream_in.close()
            if process is not None:
                result["returncode"] = process.returncode
                if process.poll() is None:
                    try:
                        cleanup_live_child()
                        result["returncode"] = process.returncode
                    except BaseException as error:
                        result["cleanup_errors"].append({"live_child": repr(error)})
                try:
                    try:
                        os.waitpid(process.pid, os.WNOHANG)
                    except ChildProcessError:
                        result["ECHILD"] = True
                    else:
                        raise ValueError("direct child still waitable")
                except BaseException as error:
                    result["cleanup_errors"].append({"reap": repr(error)})
                try:
                    os.killpg(process.pid, 0)
                except ProcessLookupError:
                    result["original_group_absent"] = True
                except BaseException as error:
                    result["cleanup_errors"].append({"group_unconfirmed": repr(error)})
                else:
                    result["cleanup_errors"].append({"group_unconfirmed": "group exists; no late blind signal"})
            # One failed stream or domain must never skip the other original.
            for name, path in (("stdout", stdout), ("stderr", stderr)):
                try:
                    result[name] = self.regular(path, maximum=MAX_FILE if large and name=="stdout" else 16 << 20)
                except BaseException as error:
                    result["cleanup_errors"].append({name: repr(error)})
            result["finished_ns"] = time.monotonic_ns()
            self.report["commands"].append(result)
            self.save(self.evidence / (label + ".RESULT.json"), wire(result))
        need(time.monotonic_ns() < command_deadline, "complete command publication exceeded its deadline: " + label)
        self.tick()
        need(result["returncode"] == 0 and not result["timed_out"] and result["error"] is None
             and not result["cleanup_errors"] and result["ECHILD"] and result["original_group_absent"],
             "metadata command failed: " + label)
        return stdout

    def git(self, label, root, args, **kwargs):
        return self.command(label, [self.value["execution"]["git"], "-C", str(root), *args], **kwargs)

    def admit_execution(self):
        e = self.value["execution"]
        need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3] == (3, 14, 10)
             and platform.system() == "Linux" and platform.machine() == "x86_64"
             and os.getuid() == os.geteuid() > 0, "original isolated unprivileged strict Linux Python required")
        need(sys.prefix == sys.base_prefix == e["python_prefix"]
             and str(Path(sys.executable).resolve(strict=True)) == e["python"], "actual Python domain differs")
        need(pin(Path(e["python"]).read_bytes()) == e["python_pin"], "actual Python full executable differs")
        import jsonschema
        import z3
        versions = {k: importlib.metadata.version(k) for k in e["dependencies"]}
        need(versions == e["dependencies"] and z3.get_version_string() == "4.15.4", "actual fixed metadata dependencies differ")
        modules = [jsonschema, z3]
        if "PyYAML" in e["dependencies"]:
            import yaml
            modules.append(yaml)
        for module in modules:
            need(Path(module.__file__).resolve(strict=True).is_relative_to(Path(e["python_prefix"])),
                 "dependency imported outside private prefix")
        self.report["execution"] = {"python": sys.version, "prefix": sys.prefix,
            "base_prefix": sys.base_prefix, "dependencies": versions,
            "z3_version": z3.get_version_string()}
        if "PyYAML" in e["dependencies"]:
            self.report["execution"]["yaml_version"] = yaml.__version__
        self.capture("PYTHON_PREFIX", canonical(e["python_prefix"]))
        self.read_ref("IMPLEMENTATION", self.value["implementation"], 1 << 20)
        need(Path(__file__).resolve(strict=True) == Path(self.value["implementation"]["path"]),
             "actual preparation implementation differs")
        self.capture("GIT_TOOL", Path(e["git"]), single=True, tool=True)
        self.capture("LOADER_ALIAS", Path(e["loader"]), single=True, tool=True)
        loaded = self.command("git.loader", [e["loader"], "--list", e["git"]], maximum=15).read_text()
        need("not found" not in loaded, "Git loader dependency missing")
        paths = sorted(set(re.findall(r"(/[^\s()]+)\s+\(0x[0-9a-f]+\)", loaded)))
        need(bool(paths), "Git loader dependencies absent")
        for i, path in enumerate(paths):
            self.capture("GIT_MAPPING_"+str(i), Path(path), single=True, tool=True)
        raw = Path("/proc/self/maps").read_bytes()
        self.save(self.evidence/"PYTHON_MAPS_BEFORE.txt", raw)
        self.mappings = sorted({line.split(None, 5)[5].decode().strip() for line in raw.splitlines()
                               if len(line.split(None, 5)) == 6 and line.split(None, 5)[5].startswith(b"/")})
        for i, path in enumerate(self.mappings):
            self.capture("PYTHON_MAPPING_"+str(i), Path(path).resolve(strict=True), single=True, tool=True)
        self.command("git.version", [e["git"], "--version"], maximum=15)
        disk = os.statvfs(self.root)
        need(disk.f_bavail * disk.f_frsize >= self.value["minimum_available_bytes"], "new task storage admission failed")

    def expected_rows(self, label, expected):
        raw = self.read_ref(label+".EXPECTED_ROWS", expected["rows"])
        rows = document(raw)
        need(type(rows) is list and len(rows) == expected["files"], "complete expected row list required")
        result = {}
        for row in rows:
            exact(row, {"path", "mode", "bytes", "sha256", "git_blob"}, "closed complete source row required")
            name = relative(row["path"])
            need(name not in result and row["mode"] in ("100644", "100755")
                 and hexadecimal(row["git_blob"], 40), "duplicate or unsupported source entry")
            pin_shape({k: row[k] for k in ("bytes", "sha256")})
            result[name] = row
        need(sum(row["bytes"] for row in rows) == expected["bytes"], "complete expected byte count differs")
        return result

    def admit_repository(self, label, repo, expected, *, preserve_boundary=None, clone_source_boundary=None):
        need(preserve_boundary is None or clone_source_boundary is None, "one explicit shallow relationship required")
        canonical(str(repo))
        need((repo/".git").is_dir() and not (repo/".git").is_symlink(), "normal independent checkout required")
        # Freeze physical Git before any Git observation, including failures.
        self.capture(label+".GIT", repo/".git")
        for name in ("objects/info/alternates", "objects/info/http-alternates", "info/grafts"):
            need(not (repo/".git"/name).exists(), "external or rewritten object source refused")
        replace = repo/".git/refs/replace"
        need(not replace.exists() or not any(replace.iterdir()), "replace refs refused")
        head = self.git(label+".head", repo, ["rev-parse", "HEAD"]).read_text().strip()
        need(head == expected["commit"], "actual normal HEAD differs")
        raw = self.git(label+".commit", repo, ["cat-file", "commit", head]).read_bytes()
        need(pin(raw) == expected["raw"]
             and hashlib.sha1(b"commit "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == head,
             "actual complete raw commit differs")
        header = raw.split(b"\n\n", 1)[0].splitlines()
        need([x[5:].decode() for x in header if x.startswith(b"tree ")] == [expected["tree"]]
             and [x[7:].decode() for x in header if x.startswith(b"parent ")] == expected["parents"],
             "actual raw tree/ordered parents differ")
        wanted = self.expected_rows(label, expected)
        listed = self.git(label+".ls-tree", repo, ["ls-tree", "-r", "-z", "--full-tree", head]).read_bytes()
        need(listed.endswith(b"\0"), "incomplete actual ls-tree")
        entries = {}
        for record in listed[:-1].split(b"\0"):
            meta, name = record.split(b"\t", 1)
            mode, kind, oid = meta.decode("ascii").split(" ")
            name = relative(name.decode("utf-8"))
            need(kind == "blob" and name not in entries, "ambiguous or non-blob Git source")
            entries[name] = (mode, oid)
        need(entries == {n: (r["mode"], r["git_blob"]) for n, r in wanted.items()}, "complete Git rows differ")
        index = self.git(label+".index", repo, ["ls-files", "--stage", "-z"]).read_bytes()
        indexed = {}
        need(index.endswith(b"\0"), "incomplete actual index")
        for record in index[:-1].split(b"\0"):
            meta, name = record.split(b"\t", 1)
            mode, oid, stage = meta.decode("ascii").split(" ")
            name = name.decode("utf-8")
            need(stage == "0" and name not in indexed, "unmerged or duplicate index entry")
            indexed[name] = (mode, oid)
        need(indexed == entries, "original clean-index relationship differs")
        observed = self.capture(label+".SOURCE", repo, skip_git=True)
        actual = {Path(r["path"]).relative_to(repo).as_posix(): r for r in observed if r["kind"] != "directory"}
        need(set(actual) == set(wanted), "complete worktree membership differs")
        for name, row in wanted.items():
            item = actual[name]
            need(item["kind"] == "file" and all(item[k] == row[k] for k in ("bytes", "sha256", "git_blob"))
                 and stat.S_IMODE(item["native9"]["st_mode"]) == (0o755 if row["mode"] == "100755" else 0o644),
                 "complete source bytes or physical mode differs: " + name)
        shallow_path = repo/".git/shallow"
        boundary = shallow_path.read_bytes() if shallow_path.exists() else b""
        names = validate_shallow(boundary)
        if preserve_boundary is not None:
            need(boundary == preserve_boundary, "observed donor shallow boundary changed")
        if clone_source_boundary is not None:
            source_names = validate_shallow(clone_source_boundary)
            need(set(names) == set(source_names), "Git clone changed shallow boundary IDs")
            self.report.setdefault("clone_shallow_relations", {})[label] = {
                "source": {**pin(clone_source_boundary),
                           "base64": base64.b64encode(clone_source_boundary).decode()},
                "clone": {**pin(boundary), "base64": base64.b64encode(boundary).decode()},
                "boundary_ids": sorted(names),
                "raw_bytes_equal": boundary == clone_source_boundary,
                "relation": "same unique complete commit IDs across actual Git clone; each repository remains byte-frozen"}
        shallow = self.git(label+".shallow", repo, ["rev-parse", "--is-shallow-repository"]).read_text().strip()
        need(shallow == ("true" if boundary else "false"), "actual shallow state differs")
        self.git(label+".fsck", repo, ["fsck", "--full", "--strict", "--no-reflogs"], maximum=60)
        return {"path": str(repo), "identity": expected, "raw_commit": raw,
                "rows": [wanted[k] for k in sorted(wanted)], "shallow": boundary}

    def close(self):
        for name, domain in self.domains.items():
            after = []
            result = {"before": domain.get("before_ref"), "before_complete": domain["before"] is not None}
            try:
                if domain["single"]:
                    after.append(self.item(Path(domain["path"]), tool=True) if domain.get("tool", False) else self.item(Path(domain["path"])))
                else:
                    self.snapshot(Path(domain["path"]), domain["skip_git"], after)
                need(domain["before"] is not None and after == domain["before"], "complete domain changed")
                result["equal"] = True
            except BaseException as error:
                result.update(equal=False, error=repr(error))
                self.report["closure"].append({"domain": name, "error": repr(error)})
            try:
                result["after"] = self.save(self.evidence/(name+".AFTER.json"), wire(after))
            except BaseException as error:
                result["save_error"] = repr(error)
                self.report["closure"].append({"domain": name, "save_error": repr(error)})
            self.report["domains"][name] = result
        if self.mappings is not None:
            try:
                raw = Path("/proc/self/maps").read_bytes()
                self.save(self.evidence/"PYTHON_MAPS_AFTER.txt", raw)
                after = sorted({line.split(None, 5)[5].decode().strip() for line in raw.splitlines()
                                if len(line.split(None, 5)) == 6 and line.split(None, 5)[5].startswith(b"/")})
                need(after == self.mappings, "complete actual Python mapping set changed")
            except BaseException as error:
                self.report["closure"].append({"mappings": repr(error)})

    def finish(self, payload=None):
        self.close()
        self.report["finished_ns"] = time.monotonic_ns()
        self.report["elapsed_seconds"] = (self.report["finished_ns"]-self.start)/1e9
        if self.report["closure"] or self.report["finished_ns"] >= self.deadline:
            self.report["status"] = "FAIL"
        # The transferable manifest can only be written after all captured tails.
        if payload is not None and self.report["status"] == "PASS_METADATA_ONLY":
            self.report["export_manifest"] = self.save(self.root/"EXPORT.json", wire(payload))
        report_ref = self.save(self.evidence/"REPORT.json", wire(self.report))
        final = {"schema": SCHEMA+".terminal", "status": self.report["status"], "report": report_ref,
                 "started_ns": self.start, "deadline_ns": self.deadline,
                 "finished_ns": time.monotonic_ns(), "product_executions": 0,
                 "ordinary_sources_qualified": False, "closure": self.report["closure"]}
        self.save(self.root/"FINAL.json", wire(final))
        final_ok = self.report["status"] == "PASS_METADATA_ONLY" and time.monotonic_ns() < self.deadline
        print(wire(final).decode(), end="", flush=True)
        return 0 if final_ok and time.monotonic_ns() < self.deadline else 1


def validate_shallow(raw):
    need(raw == b"" or raw.endswith(b"\n"), "unterminated actual shallow boundary")
    names = raw.decode("ascii").splitlines()
    need(all(hexadecimal(x, 40) for x in names) and len(names) == len(set(names)),
         "complete actual shallow boundary required")
    return names


def object_catalog(raw):
    need(raw.endswith(b"\n"), "complete actual object catalog required")
    records = {}
    for line in raw.decode("ascii").splitlines():
        fields = line.split(" ")
        need(len(fields) == 3 and hexadecimal(fields[0], 40)
             and fields[1] in ("blob", "tree", "commit", "tag") and fields[2].isdigit()
             and int(fields[2]) <= MAX_FILE and fields[0] not in records, "invalid actual Git object catalog")
        records[fields[0]] = (fields[1], int(fields[2]))
    need(0 < len(records) <= MAX_RECORDS, "actual Git object count outside bound")
    return records


def clone_final(session, role):
    repo = session.root/NAMES[role]
    git = session.value["execution"]["git"]
    donor = session.value["donors"][role]
    need(type(donor) is dict and same_identity(donor["identity"], session.value["final"][role]),
         "actual final donor identity required before local clone: " + role)
    observed = session.admit_repository("DONOR."+role, Path(donor["path"]), donor["identity"])
    boundary = observed["shallow"]
    previous_umask = os.umask(0o022)
    try:
        session.command(role+".clone", [git, "clone", "--no-local", "--no-hardlinks", "--no-checkout",
                                        donor["path"], str(repo)])
        session.git(role+".origin", repo, ["remote", "set-url", "origin", ORIGINS[role]])
        hooks = session.root/(role+".empty-hooks")
        hooks.mkdir(mode=0o700)
        for i, (key, value) in enumerate((("core.hooksPath", str(hooks)), ("core.fsmonitor", "false"),
                                        ("gc.auto", "0"), ("maintenance.auto", "false"))):
            session.git(role+".config."+str(i), repo, ["config", "--local", key, value])
        session.git(role+".checkout", repo, ["checkout", "--detach", session.value["final"][role]["commit"]])
    finally:
        os.umask(previous_umask)
    return session.admit_repository(role, repo, session.value["final"][role], clone_source_boundary=boundary)


def export_objects(session):
    package = {"schema": SCHEMA+".objects", "metadata_only": True,
               "final": session.value["final"], "roles": {}, "files": {}}
    for role in ROLES:
        actual = clone_final(session, role)
        repo = Path(actual["path"])
        catalog_path = session.git(role+".catalog", repo,
            ["cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize)"])
        catalog = catalog_path.read_bytes()
        records = object_catalog(catalog)
        for boundary in validate_shallow(actual["shallow"]):
            need(records.get(boundary, (None,))[0] == "commit", "actual shallow object is missing")
        object_ids = session.root/(role+".object-ids.txt")
        session.save(object_ids, ("\n".join(sorted(records))+"\n").encode())
        packed = session.git(role+".pack", repo, ["-c", "pack.threads=1", "-c", "pack.windowMemory=32m",
                             "pack-objects", "--stdout"],
                             stdin_path=object_ids, large=True)
        session.capture(role+".PACK", packed, single=True)
        pack_record = session.regular(packed)
        package["files"][role+".pack"] = {"path": str(packed), **{k:pack_record[k] for k in ("bytes","sha256")}}
        for suffix, raw in ((".objects.txt", catalog),
                            (".rows.json", Path(actual["identity"]["rows"]["path"]).read_bytes()),
                            (".commit.raw", actual["raw_commit"]), (".shallow", actual["shallow"])):
            name = role+suffix
            reference = session.save(session.root/name, raw)
            session.capture(role+suffix.replace(".", "_"), Path(reference["path"]), single=True)
            package["files"][name] = reference
        package["roles"][role] = {"identity": actual["identity"], "source": actual["path"],
                                  "objects": len(records), "shallow_base64": base64.b64encode(actual["shallow"]).decode()}
    session.report["status"] = "PASS_METADATA_ONLY"
    return package


def import_objects(session):
    selection = session.value["export"]
    manifest_raw = session.read_ref("EXPORT_MANIFEST", selection["manifest"])
    report_raw = session.read_ref("EXPORT_REPORT", selection["report"])
    terminal_raw = session.read_ref("EXPORT_TERMINAL", selection["final"])
    package, report, terminal = map(document, (manifest_raw, report_raw, terminal_raw))
    need(package["schema"] == SCHEMA+".objects" and package["metadata_only"] is True
         and all(same_identity(package["final"][role],session.value["final"][role]) for role in ROLES),
         "export binds another complete ordinary tuple")
    need(report["schema"] == SCHEMA and report["phase"] == "export"
         and report["status"] == "PASS_METADATA_ONLY" and report["error"] is None
         and report["closure"] == [] and report["product_executions"] == 0
         and report["seconds"] == SECONDS and report["cleanup_seconds"] == CLEANUP_SECONDS
         and report["outer_seconds"] == OUTER_SECONDS
         and report["started_ns"] < report["finished_ns"] < report["deadline_ns"]
         and report["deadline_ns"] == report["started_ns"]+SECONDS*1000000000
         and {k:report["export_manifest"][k] for k in ("bytes","sha256")} == pin(manifest_raw),
         "complete successful export report required")
    need(terminal["schema"] == SCHEMA+".terminal" and terminal["status"] == "PASS_METADATA_ONLY"
         and terminal["closure"] == [] and terminal["product_executions"] == 0
         and terminal["started_ns"] == report["started_ns"] and terminal["deadline_ns"] == report["deadline_ns"]
         and report["finished_ns"] <= terminal["finished_ns"] < terminal["deadline_ns"]
         and {k:terminal["report"][k] for k in ("bytes","sha256")} == pin(report_raw),
         "actual exported report publication is missing or late")
    session.report["actual_export_process"] = export_process(session,selection,report,terminal_raw)
    exact(package["roles"], ROLES, "three actual export roles required")
    exact(package["files"], selection["files"], "complete transferred export members required")
    for name, ref in selection["files"].items():
        need({k:ref[k] for k in ("bytes","sha256")} == {k:package["files"][name][k] for k in ("bytes","sha256")},
             "transferred file does not match actual export manifest")
        record = session.capture("TRANSFER."+name, canonical(ref["path"]), single=True)[0]
        need({k:record[k] for k in ("bytes","sha256")} == {k:ref[k] for k in ("bytes","sha256")},
             "complete transferred file pin differs")
    ordinary = {}
    for role in ROLES:
        inputs = {suffix:Path(selection["files"][role+suffix]["path"]) for suffix in
                  (".pack", ".objects.txt", ".rows.json", ".commit.raw", ".shallow")}
        boundary = inputs[".shallow"].read_bytes()
        names = validate_shallow(boundary)
        catalog = object_catalog(inputs[".objects.txt"].read_bytes())
        need(all(catalog.get(name, (None,))[0] == "commit" for name in names), "shallow marker lacks actual object")
        role_record = package["roles"][role]
        need(same_identity(role_record["identity"],session.value["final"][role])
             and role_record["objects"] == len(catalog)
             and base64.b64decode(role_record["shallow_base64"], validate=True) == boundary,
             "actual complete export role/boundary differs")
        expected = session.value["final"][role]
        need(pin(inputs[".commit.raw"].read_bytes()) == expected["raw"], "transferred raw commit differs")
        wanted = session.expected_rows("TRANSFER_FINAL."+role, expected)
        transported_rows = document(inputs[".rows.json"].read_bytes())
        need(type(transported_rows) is list
             and sorted(transported_rows,key=lambda row:row["path"]) == [wanted[n] for n in sorted(wanted)]
             and pin(inputs[".rows.json"].read_bytes()) == {k:expected["rows"][k] for k in ("bytes","sha256")},
             "complete original published source inventory differs")
        repo = session.root/NAMES[role]
        prior = os.umask(0o022)
        try:
            session.command(role+".init", [session.value["execution"]["git"], "init", str(repo)])
            hooks = session.root/(role+".empty-hooks")
            hooks.mkdir(mode=0o700)
            for i, (key, value) in enumerate((("core.hooksPath", str(hooks)), ("core.fsmonitor", "false"),
                                            ("gc.auto", "0"), ("maintenance.auto", "false"))):
                session.git(role+".config."+str(i), repo, ["config", "--local", key, value])
            if boundary:
                session.save(repo/".git/shallow", boundary, mode=0o644)
            session.git(role+".index-pack", repo, ["index-pack", "--strict", "--stdin"],
                        stdin_path=inputs[".pack"], large=True)
            session.git(role+".selected-ref", repo, ["update-ref", "refs/heads/selected-input", expected["commit"]])
            session.git(role+".checkout", repo, ["checkout", "--detach", expected["commit"]])
        finally:
            os.umask(prior)
        actual_catalog = session.git(role+".catalog", repo,
            ["cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize)"]).read_bytes()
        need(object_catalog(actual_catalog) == catalog, "actual imported Git object catalog differs")
        actual = session.admit_repository(role, repo, expected, preserve_boundary=boundary)
        ordinary[role] = {"path": actual["path"], "identity": expected,
                          "shallow_base64": base64.b64encode(boundary).decode(),
                          "git_objects": len(catalog)}
    session.report.update(status="PASS_METADATA_ONLY", ordinary=ordinary,
        next_required="Original TRANSPORT_GIT metadata for all three; fresh original V4 tool admission; root-bound foundation")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.parse_args()
    raw = sys.stdin.buffer.read((1 << 20)+1)
    need(len(raw) <= 1 << 20, "bounded explicit preparation input required")
    value = validate_input(document(raw))  # Reject unbound identities before creating any directory.
    session = Session(value, raw)
    package = None
    try:
        session.admit_execution()
        if value["phase"] == "export":
            package = export_objects(session)
        elif value["phase"] == "import":
            import_objects(session)
        else:
            incoming = session.root/"incoming"
            incoming.mkdir(mode=0o700)
            session.report.update(status="PASS_METADATA_ONLY", create_only_inbox=str(incoming),
                                  files_uploaded=0, imported_objects=0)
    except BaseException as error:
        session.report.update(status="FAIL", error={"type":type(error).__name__, "message":str(error),
                                                  "traceback":traceback.format_exc()})
    return session.finish(package)


if __name__ == "__main__":
    raise SystemExit(main())
