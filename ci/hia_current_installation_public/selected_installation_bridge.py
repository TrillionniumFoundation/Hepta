#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bridge complete ordinary V4 evidence to real selected-release inputs.

This independent operator bundle is NOT hia_release_bundle.py evidence and
does not fabricate GitHub context, a workflow build record, or signing authority.
Producer mode creates B with the original public 3600/+3 installation owner,
observes two real subjects, and initializes two real native ledgers.
Controller mode invokes the unchanged reviewed connected-business consumer.
A same-machine cloud producer cannot satisfy its genuine distinct-host gate.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import signal
import shlex
import stat
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import zipfile

SCHEMA = "hepta.audit.selected-release-input-bridge.v1"
BUSINESS_PROFILE = "hepta.runtime.cross-host-selected-business.connected.v2"
METADATA_SCHEMA = "hepta.audit.connected-installed-subject-metadata.v2"
PRODUCER_SECONDS, BUSINESS_SECONDS, CONTROLLER_SECONDS, CLEANUP_SECONDS = 6000, 10800, 11400, 3
_ACTIVE_DEADLINE = None
MAX_PACKAGE, MAX_BUNDLE = 512 << 20, 2 << 30
FIELDS = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
SOURCE_NAMES = {"DRIVER.py", "SSH_WRAPPER.py", "CARGO_EXECUTABLE.py",
                "selected_connected_metadata.py", "selected_connected_business.py",
                "selected_installation_bridge.py", "MAKE_SELECTED_BINDING.py", "V4_FOUNDATION.py"}


def need(value, message):
    if not value:
        raise ValueError(message)


def exact(value, fields, message):
    need(type(value) is dict and set(value) == set(fields), message)


def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode()


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def document(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw, path=None):
    return {**({"path": str(path)} if path is not None else {}),
            "bytes": len(raw), "sha256": digest(raw)}


def native(info):
    return {key: getattr(info, key) for key in FIELDS}


def canonical(path, exists=True):
    path = Path(path)
    need(path.is_absolute() and path.resolve(strict=exists) == path
         and all(part not in ("", ".", "..") for part in path.parts[1:]),
         "canonical ordinary path required")
    return path


def check(deadline_ns):
    need(time.monotonic_ns() < deadline_ns, "new bridge absolute deadline expired")


def read(path, limit=64 << 20):
    path = canonical(path)
    before = native(path.lstat())
    need(stat.S_ISREG(before["st_mode"]) and before["st_uid"] in (0, os.geteuid())
         and before["st_nlink"] == 1 and not before["st_mode"] & 0o7022
         and 0 <= before["st_size"] <= limit, "ordinary bounded bridge input required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        need(native(os.fstat(fd)) == before, "bridge input open differs")
        raw = bytearray()
        while len(raw) < before["st_size"]:
            if _ACTIVE_DEADLINE is not None:
                check(_ACTIVE_DEADLINE)
            part = os.read(fd, min(1 << 20, before["st_size"] - len(raw)))
            need(bool(part), "input ended early")
            raw.extend(part)
        need(not os.read(fd, 1) and native(os.fstat(fd)) == native(path.lstat()) == before,
             "bridge input changed")
        return bytes(raw), {**pin(raw, path), "native9": before}
    finally:
        os.close(fd)


def save(path, raw):
    path = canonical(path, False)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        pending = memoryview(raw)
        while pending:
            count = os.write(fd, pending)
            need(count > 0, "incomplete bridge write")
            pending = pending[count:]
        os.fsync(fd)
    finally:
        os.close(fd)
    return pin(raw, path)


def checked_identity(value):
    exact(value, {"head", "tree", "parents"}, "closed actual Git identity required")
    need(all(type(value[key]) is str and re.fullmatch("[0-9a-f]{40}", value[key])
             for key in ("head", "tree"))
         and type(value["parents"]) is list and 1 <= len(value["parents"]) <= 3
         and len(set(value["parents"])) == len(value["parents"])
         and all(type(parent) is str and re.fullmatch("[0-9a-f]{40}", parent)
                 for parent in value["parents"]), "actual complete ordered Git identity differs")
    return value


def checked_binding(raw):
    value = document(raw)
    exact(value, {"schema", "ready", "core", "runtime", "carrier", "sources", "foundation_profile"},
          "closed final publication binding required")
    need(value["schema"] == SCHEMA + ".binding" and value["ready"] is True,
         "unbound final Core/Runtime/carrier cannot start this bridge")
    need(value["foundation_profile"] in ("github-disposable-ssh-v1", "private-local-ssh-v1"),
         "explicit original GitHub or operator foundation profile required")
    for key in ("core", "runtime", "carrier"):
        checked_identity(value[key])
    exact(value["sources"], SOURCE_NAMES, "all eight complete external sources required")
    for name, row in value["sources"].items():
        exact(row, {"bytes", "sha256"}, "complete external source pin required")
        need(type(row["bytes"]) is int and 0 < row["bytes"] <= 1 << 20
             and type(row["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
             "invalid external source pin: " + name)
    return value


def load_module(path, expected, name):
    raw, physical = read(path, 1 << 20)
    need(pin(raw) == expected and name not in sys.modules, "reviewed external module differs")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        need(canonical(module.__file__) == canonical(path)
             and module.__spec__.origin == str(path)
             and read(path, 1 << 20) == (raw, physical), "external module origin changed")
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def admit_business_terminal(report, final, command, report_raw, remote_actual, deadline, now_ns):
    need(report["status"] == "PASSED" and report["closure"] == []
         and final["status"] == "PASSED" and final["closure"] == []
         and final["report_sha256"] == digest(report_raw)
         and int(final["deadline_ns"]) == deadline
         and int(final["final_monotonic_ns"]) < deadline
         and command["returncode"] == 0 and command["finished_ns"] < deadline
         and command["timed_out"] is False and command["error"] is None
         and command["cleanup_errors"] == []
         and report["remote_before"] == remote_actual
         and all(report["checks"].values()) and report["checks"] and now_ns < deadline,
         "actual business process, complete report, host, cleanup and final deadline did not all pass")


class Bridge:
    def __init__(self, args):
        self.args = args
        self.start = time.monotonic_ns()
        global _ACTIVE_DEADLINE
        seconds = PRODUCER_SECONDS if args.mode == "produce" else CONTROLLER_SECONDS
        self.deadline = self.start + seconds * 1_000_000_000
        _ACTIVE_DEADLINE = self.deadline
        self.output = canonical(args.output, False)
        need(not self.output.exists() and self.output.parent.is_dir(),
             "fresh evidence output required; never retry an unknown bridge")
        self.output.mkdir(mode=0o700)
        self.temporary = self.output / "tmp"
        self.temporary.mkdir(mode=0o700)
        self.cleanups = []
        self.input_custody = {}
        self.report = {"schema": SCHEMA, "mode": args.mode, "status": "STARTED",
            "started_ns": self.start, "deadline_ns": self.deadline, "seconds": seconds,
            "commands": [], "closure": [], "error": None,
            "scope": {"original_v4_owner_budgets_changed": False,
                      "original_release_workflow_record_synthesized": False,
                      "github_identity_manufactured": False,
                      "independent_operator_installation_inputs": True,
                      "portable_installation_qualification": False,
                      "same_machine_cloud_is_cross_host": False,
                      "business_executed_by_producer": False,
                      "legacy_gate_inherited": False, "installed_manager_gate_inherited": False,
                      "whole_worker_native": False, "hosted_python": True}}
        self.number = 0

    def defer(self, order, name, function):
        self.cleanups.append((order, name, function))

    def capture_input(self, name, path, maximum):
        """Register each complete raw/native9 tail immediately after its read."""
        need(name not in self.input_custody, "duplicate independently captured input")
        raw, before = read(path, maximum)
        path = canonical(path)
        self.input_custody[name] = (path, raw, before, maximum)
        self.report.setdefault("input_before", {})[name] = before
        self.defer(5, "input:" + name, lambda name=name: self.recheck_captured_input(name))
        return raw, before

    def recheck_captured_input(self, name):
        path, raw, before, maximum = self.input_custody[name]
        observations = self.report.setdefault("input_after", {})
        try:
            actual_raw, actual = read(path, maximum)
            observations[name] = {"status": "OBSERVED", "after": actual}
            need(actual_raw == raw and actual == before,
                 "complete input bytes/SHA/native9 changed: " + name)
            observations[name]["status"] = "PASS"
        except BaseException as error:
            observations.setdefault(name, {})["status"] = "FAIL"
            observations[name]["error"] = repr(error)
            raise

    def register_original_source_tails(self):
        # Registration precedes the initial complete check and all installation,
        # Python and Cargo admission. One rejected domain never hides another.
        for name in ("runtime", "transport"):
            root = Path(self.data[name + "_root"])
            reference = self.data[name + "_identity"]["snapshot"]
            def recheck(name=name, root=root, reference=reference):
                observations = self.report.setdefault("original_source_after", {})
                try:
                    self.d.check_snapshot(root, self.held,
                        self.d.document(self.held.pinned(reference)))
                    observations[name] = {"status": "PASS"}
                except BaseException as error:
                    observations[name] = {"status": "FAIL", "error": repr(error)}
                    raise
            self.defer(5, "original_source:" + name, recheck)
        if self.binding["foundation_profile"] == "private-local-ssh-v1":
            def operator_tail():
                observations = self.report.setdefault("original_source_after", {})
                try:
                    actual = self.wrapper.operator_root_binding(self.data["plan_value"]["operator_root"])
                    need(actual == self.data["operator_root_identity"],
                         "actual operator root identity changed")
                    observations["operator_root"] = {"status": "PASS", "after": actual}
                except BaseException as error:
                    observations["operator_root"] = {"status": "FAIL", "error": repr(error)}
                    raise
            self.defer(5, "original_source:operator_root", operator_tail)

    def close(self):
        for _, name, operation in sorted(self.cleanups, key=lambda row: row[0]):
            try:
                operation()
            except BaseException as error:
                self.report["closure"].append({"domain": name, "error": repr(error)})

    def command(self, label, argv, seconds, *, cwd=None, input_raw=b"", env=None, absolute_deadline=None):
        check(self.deadline)
        self.number += 1
        folder = self.output / ("%02d-" % self.number + label)
        folder.mkdir(mode=0o700)
        started = time.monotonic_ns()
        deadline = (min(self.deadline, started + int(seconds * 1_000_000_000))
                    if absolute_deadline is None else absolute_deadline)
        need(started < deadline <= self.deadline and deadline <= started + int(seconds * 1e9),
             "explicit command deadline exceeds its original phase bound")
        record = {"argv": list(map(str, argv)), "cwd": str(cwd or self.output),
                  "environment": dict(env if env is not None else self.environment),
                  "started_ns": started, "deadline_ns": deadline, "seconds": seconds,
                  "cleanup_seconds": CLEANUP_SECONDS, "returncode": None,
                  "timed_out": False, "error": None, "cleanup_errors": [],
                  "stdin": pin(input_raw), "streams": {}}
        save(folder / "REQUEST.json", wire(record))
        process = None
        cleanup_end = None
        stdout = stderr = b""
        try:
            process = subprocess.Popen(record["argv"], cwd=record["cwd"],
                env=record["environment"], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
            record.update(pid=process.pid, parent_pid=os.getpid())
            try:
                stdout, stderr = process.communicate(input_raw, timeout=max(0.001,
                    (deadline - time.monotonic_ns()) / 1e9))
            except subprocess.TimeoutExpired as error:
                record["timed_out"] = True
                stdout, stderr = error.stdout or b"", error.stderr or b""
                cleanup_end = time.monotonic() + CLEANUP_SECONDS
                # This direct unreaped child still owns the original PID/session.
                os.killpg(process.pid, signal.SIGKILL)
                stdout, stderr = process.communicate(timeout=max(0.001, cleanup_end - time.monotonic()))
                record["cleanup_deadline_monotonic"] = cleanup_end
            record["returncode"] = process.returncode
        except BaseException as error:
            record["error"] = {"type": type(error).__name__, "message": str(error)}
        finally:
            if process is not None:
                # Preserve the primary outcome before any group probe, including EPERM.
                record["returncode"] = process.returncode
                if process.poll() is None:
                    if cleanup_end is None:
                        cleanup_end = time.monotonic() + CLEANUP_SECONDS
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                        tail_out, tail_err = process.communicate(
                            timeout=max(0.001, cleanup_end - time.monotonic()))
                        stdout, stderr = tail_out, tail_err
                        record["returncode"] = process.returncode
                    except BaseException as error:
                        record["cleanup_errors"].append({"operation": "owned_child_cleanup",
                                                          "error": repr(error)})
                try:
                    need(process.returncode is not None, "direct child was not reaped")
                    try:
                        os.waitpid(process.pid, os.WNOHANG)
                    except ChildProcessError:
                        record["ECHILD"] = True
                    else:
                        raise ValueError("original direct child remains waitable")
                    try:
                        os.killpg(process.pid, 0)
                    except ProcessLookupError:
                        record["original_group_absent"] = True
                    else:
                        raise ValueError("original group remains; no blind late signal")
                except BaseException as error:
                    record["cleanup_errors"].append({"operation": "terminal_custody_probe",
                                                      "error": repr(error)})
            for name, raw in (("stdout", stdout), ("stderr", stderr)):
                record["streams"][name] = save(folder / (name + ".bin"), raw)
            record["finished_ns"] = time.monotonic_ns()
            record["status"] = "PASS" if (record["returncode"] == 0 and not record["timed_out"]
                and record["error"] is None and not record["cleanup_errors"]
                and record["finished_ns"] < deadline) else "FAIL"
            # Retain the original child outcome before checking its full publication.
            result_raw = wire(record)
            result_ref = save(folder / "RESULT.json", result_raw)
            completed = {**record, "report": result_ref,
                         "publication": {"status": "FAIL", "deadline_ns": deadline}}
            self.report["commands"].append(completed)
            try:
                actual_raw, actual = read(folder / "RESULT.json")
                completed["publication"]["readback"] = actual
                need(actual_raw == result_raw, "complete command RESULT readback differs")
                finished_ns = time.monotonic_ns()
                completed["publication"]["finished_ns"] = finished_ns
                need(finished_ns < deadline, "complete command publication deadline expired")
                completed["publication"]["status"] = "PASS"
            except BaseException as error:
                completed["status"] = "FAIL"
                completed["publication"]["error"] = repr(error)
                raise
        need(completed["status"] == "PASS", "actual command failed: " + label)
        check(self.deadline)
        return stdout, completed

    def git_identity(self, root, expected, label):
        git = self.data["tools"]["git"]["path"]
        raw, raw_record = self.command(label + "-raw", [git, "--no-replace-objects", "--no-optional-locks", "-C", root,
                                      "cat-file", "commit", "HEAD"], 30)
        head, _ = self.command(label + "-head", [git, "--no-optional-locks", "-C", root,
                               "rev-parse", "HEAD"], 30)
        state, _ = self.command(label + "-clean", [git, "--no-optional-locks", "-C", root,
                                  "status", "--porcelain", "--untracked-files=no"], 30)
        header = raw.split(b"\n\n", 1)[0].splitlines()
        actual = {"head": head.decode("ascii").strip(),
                  "tree": next(line[5:].decode("ascii") for line in header if line.startswith(b"tree ")),
                  "parents": [line[7:].decode("ascii") for line in header if line.startswith(b"parent ")]}
        need(actual == expected and not state
             and hashlib.sha1(b"commit " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == actual["head"],
             "actual normal clean Git source differs: " + label)
        return {"identity": actual, "raw": raw_record["streams"]["stdout"]}

    def setup(self):
        need(sys.platform == "linux" and platform.machine() == "x86_64"
             and os.getuid() == os.geteuid() > 0 and sys.flags.isolated and sys.dont_write_bytecode,
             "ordinary unprivileged Linux x86-64 Python -I -B required")
        self.bundle = canonical(self.args.bundle)
        self.chain = canonical(self.args.chain)
        self.binding_raw, self.binding_physical = self.capture_input(
            "binding", self.args.binding, 1 << 20)
        self.binding = checked_binding(self.binding_raw)
        self.report["binding"] = self.binding
        self.source_custody = {}
        for name, expected in self.binding["sources"].items():
            raw, row = self.capture_input("external:" + name, self.bundle / name, 1 << 20)
            need(pin(raw) == expected, "external source byte pin differs: " + name)
            self.source_custody[name] = row
        need(canonical(Path(__file__)) == self.bundle / "selected_installation_bridge.py",
             "actual bridge must be the selected complete source")
        self.wrapper = load_module(self.bundle / "SSH_WRAPPER.py",
            self.binding["sources"]["SSH_WRAPPER.py"], "_selected_bridge_v4")
        self.d = self.wrapper.d
        need(canonical(self.d.__file__) == self.bundle / "DRIVER.py",
             "selected V4 imported a different driver")
        self.held = self.d.Held()
        self.defer(30, "all_held_complete_inputs", self.held.close)
        self.data = self.d.document(self.held.read(self.chain / "scenario/RUNTIME_INPUT.json"))
        self.register_original_source_tails()
        prepared_plan = self.wrapper.plan_shape(self.d.document(self.held.pinned(self.data["plan"])))
        need(prepared_plan == self.data["plan_value"]
             and prepared_plan["environment_profile"] == self.binding["foundation_profile"],
             "explicit bridge foundation differs from the complete original V4 plan")
        if self.binding["foundation_profile"] == "github-disposable-ssh-v1":
            need("operator_root_identity" not in self.data and "operator_root" not in prepared_plan,
                 "operator source identity cannot be borrowed by the GitHub foundation")
        self.environment = self.d.clean_environment(self.temporary)
        for reference in self.data["tools"].values():
            self.held.pinned(reference, 512 << 20)
        self.d.tools_recheck(self.held, self.data["tool_aliases"])
        self.defer(15, "original_tool_aliases", lambda: self.d.tools_recheck(self.held, self.data["tool_aliases"]))
        self.core = canonical(self.data["core_root"])
        self.runtime = canonical(self.data["runtime_root"])
        self.carrier = canonical(self.data["transport_root"])
        need(not self.output.is_relative_to(self.core) and not self.output.is_relative_to(self.runtime)
             and not self.output.is_relative_to(self.carrier), "evidence may not mutate source domains")
        self.report["source_before"] = {key: self.git_identity(path, self.binding[key], key)
            for key, path in (("core", self.core), ("runtime", self.runtime), ("carrier", self.carrier))}
        self.wrapper.check_sources(self.data, self.held)
        self.wrapper.preload_standard_extensions()
        self.public, self.modules, self.install_a, _, self.config_a, _ = \
            self.wrapper.admit_current_installation(self.data, self.held, self.deadline)
        def close_public():
            errors = self.public.close()
            need(not errors, {"public_installation_source_closure": errors})
        self.defer(10, "public_binding", close_public)
        self.core_plan = self.d.plan_shape(self.d.document(self.held.pinned(self.data["core_plan"])))
        need(self.public.core.root == self.core and self.core_plan["expected_core"]["head"] == self.binding["core"]["head"]
             and self.core_plan["expected_core"]["tree"] == self.binding["core"]["tree"],
             "original completed installation selects another Core")
        self.python_state = self.d.python_admission(self.data["python_report"], self.core_plan, self.held)
        def close_python():
            observation = {}
            try:
                self.d.python_recheck_observed(self.python_state, self.held, observation)
            finally:
                save(self.output / "PYTHON_MAPPING_AFTER.json", wire(observation))
        self.defer(20, "private_python_full_prefix_and_maps", close_python)
        self.cargo = self.d.archive_cargo_relation(SimpleNamespace(
            cargo_build=self.chain / "scenario/runtime/build/BUILD.json",
            cargo_owner_profile=self.chain / "scenario/runtime-owner/PROFILE.json"),
            self.chain, self.held, self.deadline)
        need(self.cargo is not None, "completed actual Cargo owner is required")
        self.runtime_report = self.d.document(self.held.pinned(self.cargo["actual_child_report"]))
        need(self.runtime_report["status"] == "PASS_RUNTIME_NATIVE_MCP12_RESTART"
             and self.runtime_report["actual_mcp12_qualified"] is True
             and self.runtime_report["same_key_runtime_restart_qualified"] is True,
             "complete original native MCP/restart result required")
        relation = self.wrapper.binary_recheck(self.cargo["build"]["binary_transport"], self.held, self.deadline)
        need(self.d.raw_pin(relation) == self.cargo["build"]["binary"] == self.runtime_report["actual_runtime_binary"],
             "actual completed Cargo source/copy relation differs")
        self.defer(12, "actual_completed_cargo_source_and_copy", lambda:
            self.wrapper.binary_recheck(self.cargo["build"]["binary_transport"], self.held, self.deadline))
        self.report["foundation"] = {"original_core_chain": self.data["core_chain"],
            "original_full37": self.data["full37"], "actual_installation_a": self.install_a,
            "completed_cargo_owner": self.cargo, "original_runtime_report": self.cargo["actual_child_report"],
            "original_budgets": {"core": 10800, "core_transport": 10860,
                                 "v4": 13860, "v4_transport": 13920, "cargo_mcp": 2700,
                                 "installation": 3600, "installation_cleanup": 3}}
        foundation = load_module(self.bundle / "V4_FOUNDATION.py",
            self.binding["sources"]["V4_FOUNDATION.py"], "_selected_bridge_v4_foundation")
        self.report["foundation"]["complete_original_v4"] = foundation.admit(
            self.chain, self.bundle, self.data, self.cargo, self.wrapper, self.held, self.deadline)

    def installation(self, reference):
        admitted = self.modules["full37"].completed_installation(self.public, reference, self.deadline)
        report = self.d.document(self.held.pinned(reference))
        original_input = self.d.document(self.held.pinned(report["input"]))
        self.modules["native"].checked_spec(original_input)
        child = self.d.document(self.held.pinned(report["native_installation"]))
        need([row["kind"] for row in child["sequence"]] == ["release", "worker"],
             "original native installation sequence differs")
        native_worker = self.d.document(self.held.pinned(child["sequence"][1]["report"]))
        receipt_ref = native_worker["stdout"]
        receipt_raw = self.held.pinned(receipt_ref, 1 << 20)
        need(self.d.document(receipt_raw) == native_worker["native_result"]
             and native_worker["native_result"] == report["actual_worker"]["native_result"],
             "complete original native Worker stdout receipt differs")
        need(canonical(admitted["installation"]) == Path(receipt_ref["path"]).parent / "filesystem"
             / original_input["release_name"], "native receipt is outside its actual installation")
        return {"admitted": admitted, "report": report, "input": original_input,
                "child": child, "native_worker": native_worker, "receipt": receipt_ref}

    def verify_full37(self, reference, installed, process_record):
        full37, sv = self.modules["full37"], self.modules["sv"]
        raw = self.held.pinned(reference)
        report = self.d.document(raw)
        need(report["status"] == "PASS_CURRENT_WORKER_CONFIG37" and report["error"] is None
             and report["closure"] == [] and report["qualification_seconds"] == 180
             and report["cleanup_seconds"] == 3 and report["whole_seconds"] == 570
             and report["configuration_mode2_37_qualified"] is True
             and report["mode1_cases"] == 24 and report["mode2_cases"] == 13
             and report["actual_installation"] == installed["admitted"]
             and report["common"] == self.public.common
             and report["deadline_ns"] == report["started_ns"] + 570_000_000_000
             and report["started_ns"] < report["finished_ns"] < report["deadline_ns"],
             "new B original full37 qualification is incomplete")
        specification = full37.checked_spec(self.d.document(self.held.pinned(report["input"])))
        folder = Path(reference["path"]).parent
        cases = folder / "cases"
        command = full37.original_command(self.public, specification, installed["admitted"], cases)
        materials = {key: self.held.pinned(row) for key, row in report["owner_files"].items()}
        paths = {key: str(folder / name) for key, name in
                 (("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"),
                  ("receipt_path", "owner.json"))}
        implementation = digest(self.public.capture.read(self.core / "tools/hia_selfhost_process_owner.py"))
        relation = sv.validate_owner(report["owner_returned"], materials["request"],
            materials["receipt_path"], argv=command, cwd=self.core, env=self.public.common["environment"],
            seconds=180, cleanup=3, implementation=implementation, paths=paths)
        request = self.d.document(materials["request"])
        need(report["owner_relation"] == relation and materials["stderr_path"] == b""
             and request["parent_pid"] == process_record["pid"]
             and report["started_ns"] <= request["started_ns"]
             and request["deadline_ns"] + 3_000_000_000 <= report["deadline_ns"],
             "B full37 actual original owner/caller relation differs")
        full37.read_results(self.public.capture, installed["admitted"], cases,
                            materials["stdout_path"], self.deadline)
        tree = full37.qualification_tree(self.public.capture, cases, installed["admitted"], self.deadline)
        need(tree == self.d.document(self.held.pinned(report["complete_qualification_files"])),
             "complete B full37 original evidence differs")
        return report

    def authority(self):
        if self.args.same_runner_bundle:
            need(self.args.authority is None, "cloud bundle chooses only its actual V4 authority")
            worker = self.config_a["hia_worker"]
            host = self.config_a["hosts"][worker["host"]]
            value = {"schema": SCHEMA + ".authority", "host": worker["host"],
                     "ssh_target": host["ssh_target"], "ssh_config_file": host["ssh_config_file"],
                     "controller_output": str(self.output / "UNEXECUTED_CONTROLLER"),
                     "remote_root": str(self.chain), "allowed_read_path_prefixes": [
                         str(self.core), str(self.chain), self.python_state["private_prefix"]]}
            raw = wire(value)
            authority_reference = save(self.output / "ACTUAL_CLOUD_AUTHORITY.json", raw)
        else:
            need(self.args.authority is not None, "real operator authority file required")
            raw = self.held.read(canonical(self.args.authority), 1 << 20)
            value = self.d.document(raw)
            authority_reference = pin(raw, self.args.authority)
        exact(value, {"schema", "host", "ssh_target", "ssh_config_file", "controller_output",
                      "remote_root", "allowed_read_path_prefixes"},
              "explicit finite authority projection required")
        need(value["schema"] == SCHEMA + ".authority"
             and value["host"] == self.config_a["hia_worker"]["host"]
             and type(value["ssh_target"]) is str and value["ssh_target"]
             and "\0" not in value["ssh_target"] and "\n" not in value["ssh_target"],
             "explicit original operator host/target required")
        remote = canonical(value["remote_root"])
        controller = Path(value["controller_output"])
        ssh_config = Path(value["ssh_config_file"])
        need(controller.is_absolute() and str(controller) == os.path.normpath(str(controller))
             and ssh_config.is_absolute() and str(ssh_config) == os.path.normpath(str(ssh_config))
             and remote == self.chain and stat.S_IMODE(remote.stat().st_mode) == 0o700
             and remote.stat().st_uid == os.geteuid()
             and not (remote / "owner-state").exists() and not (remote / "worker-state").exists()
             and not self.core.is_relative_to(remote) and not remote.is_relative_to(self.core),
             "new authority must use the actual original private chain root and fresh state")
        roots = value["allowed_read_path_prefixes"]
        need(type(roots) is list and 1 <= len(roots) <= 8 and len(set(roots)) == len(roots),
             "explicit small read-authority vector required")
        roots = [canonical(root) for root in roots]
        # No implicit broadening: only selected source, chain and Python domains.
        expected = {str(self.core), str(remote), self.python_state["private_prefix"]}
        need(set(map(str, roots)) == expected and all(root != Path("/") for root in roots),
             "read authority differs from the three explicit actual immutable/runtime domains")
        self.report["explicit_operator_authority"] = {"input": authority_reference,
            "value": value, "ssh_connection_verified": False, "distinct_hosts_verified": False}
        return value

    def native_policy(self):
        output = self.output / "native-ledger-build"
        argv = [sys.executable, "-I", "-B",
                str(self.core / "tools/build_hia_installed_release_ledger.py"),
                "--compiler", self.public.common["compiler"]["path"],
                "--cold-report", self.public.common["cold_report"]["path"],
                "--output", str(output)]
        self.command("native-ledger-build", argv, 180, cwd=self.core)
        manifest_raw = self.held.read(output / "manifest.json", 1 << 20)
        build_raw = self.held.read(output / "build.json", 64 << 20)
        manifest, built = self.d.document(manifest_raw), self.d.document(build_raw)
        need(manifest["schema"] == "hepta.hia.installed-release-ledger-native.v1"
             and built["status"] == "NATIVE_CANDIDATE_BUILT"
             and built["matching_cold_source_admitted"] is True
             and built["candidate_semantic_qualification"] is False
             and built["historical_qualification_transferred"] is False
             and built["manifest"] == manifest
             and built["cold_report_sha256"] == self.public.common["cold_report"]["sha256"]
             and manifest["compiler_sha256"] == self.public.common["compiler"]["sha256"]
             and Path(manifest["image_path"]).name == manifest["image_path"],
             "native policy build does not bind actual current cold source")
        image = canonical(output / manifest["image_path"])
        raw = self.held.read(image, 1 << 20)
        need(raw[:4] == b"\x7fELF" and pin(raw) == {
            "bytes": manifest["image_bytes"], "sha256": manifest["image_sha256"]},
            "complete native ledger image differs")
        return {"image": pin(raw, image), "manifest": pin(manifest_raw, output / "manifest.json"),
                "build": pin(build_raw, output / "build.json"),
                "semantic_qualification_claimed": False}

    def metadata_subject(self, name, installation):
        output = self.output / ("subject-" + name)
        setpriv = canonical(Path("/usr/bin/setpriv"))
        raw = self.held.read(setpriv, 4 << 20)
        info = setpriv.lstat()
        need(raw[:4] == b"\x7fELF" and info.st_uid == 0
             and stat.S_IMODE(info.st_mode) == 0o755 and info.st_nlink == 1,
             "actual root-owned ordinary setpriv tool required")
        self.report["metadata_launcher"] = {"tool": pin(raw, setpriv), "native9": native(info),
            "arguments": ["--no-new-privs", "--"], "only_no_new_privileges_tightened": True,
            "systemd_business_manager_qualification": False}
        argv = [str(setpriv), "--no-new-privs", "--", sys.executable, "-I", "-B",
            str(self.bundle / "selected_connected_metadata.py"), "--runtime-source", str(self.runtime),
            "--installation", installation["admitted"]["installation"],
            "--installation-receipt", installation["receipt"]["path"],
            "--receipt-sha256", installation["receipt"]["sha256"], "--output", str(output)]
        _, command = self.command("readonly-subject-" + name, argv, 126, cwd=self.core)
        report_raw = self.held.read(output / "REPORT.json", 4 << 20)
        final_raw = self.held.read(output / "FINAL.json", 1 << 20)
        report, final = self.d.document(report_raw), self.d.document(final_raw)
        need(report["schema"] == METADATA_SCHEMA and report["status"] == "PASS_SUBJECT_METADATA_ONLY"
             and report["closure"] == [] and report["whole_seconds"] == 120
             and report["per_observation_seconds"] == 15 and report["cleanup_seconds"] == 3
             and final["schema"] == METADATA_SCHEMA + ".final"
             and final["status"] == "PASS_SUBJECT_METADATA_ONLY" and final["closure"] == []
             and final["report"] == pin(report_raw, output / "REPORT.json")
             and final["deadline_monotonic"] == report["whole_deadline_monotonic"]
             and final["final_monotonic"] < final["deadline_monotonic"]
             and command["returncode"] == 0
             and report["original_installation_receipt"]["sha256"] == installation["receipt"]["sha256"]
             and report["installation"] == installation["admitted"]["installation"],
             "complete actual readonly observation failed or selected another installation")
        subject_raw = self.held.pinned(report["subject"], 1 << 20)
        subject = self.d.document(subject_raw)
        need(wire(subject) == subject_raw and subject["worker"]["installation_root"]
             == installation["admitted"]["installation"]
             and subject["installation_receipt"] == {
                 "schema": "hepta.hia.native-worker-install.v1",
                 **{key: installation["receipt"][key] for key in ("bytes", "sha256")}},
             "subject is not the complete canonical actual installation projection")
        return {"subject": report["subject"], "value": subject,
                "report": pin(report_raw, output / "REPORT.json"),
                "final": pin(final_raw, output / "FINAL.json")}

    def prepare_selection(self, name, subject, policy, authority):
        remote = Path(authority["remote_root"])
        worker = subject["value"]
        need(worker["artifact_roots"] == self.config_a["hia_worker"]["artifact_roots"]
             and all(Path(root).is_relative_to(remote) for root in worker["artifact_roots"])
             and worker["identity"]["catalog_sha256"] == self.config_a["hia_worker"]["catalog_sha256"],
             "actual selected subject would enlarge original artifact roots or change catalog")
        host = authority["host"]
        base = {"state_dir": authority["controller_output"] + ".controller-state",
                "controller_workspace_roots": [authority["controller_output"]],
                "hosts": {host: {"ssh_target": authority["ssh_target"],
                    "ssh_config_file": authority["ssh_config_file"], "platform": "linux",
                    "execution_mode": "operator", "remote_state_dir": str(remote / "owner-state"),
                    "allow_execute": True, "allow_write": True, "allow_job_network": True,
                    "allow_detached_fallback": False,
                    "allowed_read_path_prefixes": authority["allowed_read_path_prefixes"],
                    "allowed_write_path_prefixes": [str(remote)]}},
                "hia_worker": {"host": host, "working_directory": str(self.core),
                    "state_root": str(remote / "worker-state"), "timeout_seconds": 120,
                    "memory_max_bytes": 1 << 30, "artifact_roots": worker["artifact_roots"],
                    **worker["profile_overrides"]}}
        base_ref = save(self.output / ("base-" + name + ".json"), wire(base))
        selected = self.output / ("selected-" + name)
        journal = self.output / ("release-journal-" + name)
        self.command("initialize-ledger-" + name, [sys.executable, "-I", "-S", "-B",
            str(self.runtime / "tests/hia_selected_release_prepare.py"),
            "--base-config", base_ref["path"], "--subject", subject["subject"]["path"],
            "--subject-sha256", subject["subject"]["sha256"], "--helper-source", str(self.core),
            "--helper-revision", self.binding["core"]["head"], "--policy-image", policy["image"]["path"],
            "--policy-image-sha256", policy["image"]["sha256"], "--output", str(selected),
            "--journal-root", str(journal)], 60, cwd=self.runtime)
        report_raw = self.held.read(selected / "preparation.json", 1 << 20)
        report = self.d.document(report_raw)
        need(report["status"] == "INITIALIZED_NOT_WORKER_QUALIFIED"
             and report["subject_sha256"] == subject["subject"]["sha256"]
             and report["worker_dispatched"] is False and report["subject_created"] is False
             and report["worker_lifecycle_qualified"] is False
             and report["initialization_exit_code"] == 0,
             "original offline ledger initialization did not complete")
        config_raw = self.held.read(selected / "runtime-config.json", 1 << 20)
        ledger_raw = self.held.read(selected / "ledger-config.json", 1 << 20)
        return {"config": pin(config_raw, selected / "runtime-config.json"),
                "ledger": pin(ledger_raw, selected / "ledger-config.json"),
                "report": pin(report_raw, selected / "preparation.json"),
                "journal_root": str(journal), "base_configuration": base_ref}

    def produce(self):
        need(self.output.parent == self.chain, "producer output must be a new child of original private chain")
        authority = self.authority()
        a = self.installation(self.data["installation"])
        self.defer(8, "actual_installation_A_complete_tail", lambda: need(
            self.modules["full37"].completed_installation(self.public, a["admitted"]["original_report"],
                self.deadline) == a["admitted"], "original A installation changed"))
        spec_b = copy.deepcopy(a["input"])
        spec_b["release_name"] += "-selected-B"
        self.modules["native"].checked_spec(spec_b)
        restored = copy.deepcopy(spec_b)
        restored["release_name"] = a["input"]["release_name"]
        need(restored == a["input"], "new installation may change only its actual release directory name")
        b_spec = save(self.output / "B_INSTALLATION_INPUT.json", wire(spec_b))
        b_output = self.output / "installation-b"
        self.command("original-B-installation", [sys.executable, "-I", "-B",
            str(self.core / "tools/hia_current_native_installation.py"), "--input", b_spec["path"],
            "--output", str(b_output)], 3660, cwd=self.core)
        b_ref = pin(self.held.read(b_output / "REPORT.json"), b_output / "REPORT.json")
        b = self.installation(b_ref)
        self.defer(8, "actual_installation_B_complete_tail", lambda: need(
            self.modules["full37"].completed_installation(self.public, b_ref, self.deadline)
                == b["admitted"], "original B installation changed"))
        need(b["admitted"]["installation"] != a["admitted"]["installation"],
             "second original installation must have a distinct real root")
        original_37 = self.d.document(self.held.pinned(self.data["full37"]))
        original_37_input = self.d.document(self.held.pinned(original_37["input"]))
        b37_spec = copy.deepcopy(original_37_input)
        b37_spec["installation_report"] = b_ref
        self.modules["full37"].checked_spec(b37_spec)
        b37_ref = save(self.output / "B_FULL37_INPUT.json", wire(b37_spec))
        b37_output = self.output / "full37-b"
        _, b37_command = self.command("original-B-full37", [sys.executable, "-I", "-B",
            str(self.core / "tools/hia_current_worker_config_qualification.py"),
            "--input", b37_ref["path"], "--output", str(b37_output)], 570, cwd=self.core)
        b37_report_ref = pin(self.held.read(b37_output / "REPORT.json"), b37_output / "REPORT.json")
        b37_report = self.verify_full37(b37_report_ref, b, b37_command)
        self.defer(9, "actual_B_full37_complete_tail", lambda:
            self.verify_full37(b37_report_ref, b, b37_command))
        policy = self.native_policy()
        releases = {}
        for name, installed, full37_ref in (("a", a, self.data["full37"]), ("b", b, b37_report_ref)):
            observed = self.metadata_subject(name, installed)
            prepared = self.prepare_selection(name, observed, policy, authority)
            prepared["controller_configuration_utf8"] = self.held.pinned(prepared["config"], 1 << 20).decode("utf-8")
            releases[name] = {"installation": installed["admitted"], "receipt": installed["receipt"],
                "full37": full37_ref, "subject": observed["subject"], "metadata": {
                    "report": observed["report"], "final": observed["final"]}, **prepared}
        need(releases["a"]["subject"]["sha256"] != releases["b"]["subject"]["sha256"],
             "two real installation subjects required")
        identity = {"system": platform.system(), "machine": platform.machine(), "node": platform.node(),
                    "machine_identity_sha256": digest(Path("/etc/machine-id").read_bytes().strip())}
        need(identity["system"] == "Linux" and identity["machine"] == "x86_64",
             "selected Worker platform differs")
        material = {"schema": SCHEMA + ".worker-material", "status": "PREPARED_NOT_BUSINESS_QUALIFIED",
            "ready_for_business": False, "cloud_bundle_only": self.args.same_runner_bundle,
            "core": self.binding["core"], "runtime": self.binding["runtime"],
            "carrier": self.binding["carrier"], "producer_source": self.binding["sources"],
            "actual_worker_identity": identity, "worker_source": str(self.core),
            "observation_python": str(Path(sys.executable).resolve(strict=True)),
            "authority": authority, "original_foundation": self.report["foundation"],
            "native_policy": policy, "releases": releases,
            "installation_relocated": False, "portable_authority": False,
            "ssh_connection_verified": False, "distinct_hosts_verified": False,
            "original_business_job_keys": [], "business_lease_created": False,
            "worker_business_lifecycle_qualified": False}
        material_ref = save(self.output / "WORKER_MATERIAL.json", wire(material))
        self.report["worker_material"] = material_ref
        self.report["installable_bundle"] = self.bundle_installations(material, (a, b))
        self.report["status"] = "PASS_REAL_INSTALLATION_INPUTS_ONLY"


    def bundle_installations(self, material, installed_pair):
        """Portable collection bytes plus provenance; never portable ledger authority."""
        target = self.output / "INSTALLABLE_AB.zip"
        members = []
        manifest = {"schema": SCHEMA + ".installable-operator-collections",
            "core": self.binding["core"], "runtime": self.binding["runtime"],
            "scope": {"ordinary_release_workflow_build_record": False,
                      "complete_worker_installation_inherited_on_copy": False,
                      "ledger_or_ssh_authority_portable": False,
                      "original_two_host_business_qualified": False},
            "destination_requirements": {
                "real_worker_installation": "Run original source-bound 201/17 and full37 on the actual destination.",
                "subject_and_ledger": "Run this producer there with fresh explicit authority and full original receipts.",
                "same_key_recovery": "Use the resulting native ledger and original frozen keys; never import invented keys.",
                "collection_only": ["hia-release-set", "install", "<fresh-ordinary-depot>", "<exact-package-sha256>"]},
            "source_worker_material": self.report["worker_material"], "releases": {}}
        requests = []
        for name, installed in zip(("a", "b"), installed_pair, strict=True):
            selected = material["releases"][name]
            subject = self.d.document(self.held.pinned(selected["subject"], 1 << 20))
            installation = canonical(installed["admitted"]["installation"])
            package_sha = subject["collection"]["sha256"]
            package_path = installation / "store.hiapack"
            verifier_path = installation / "store" / package_sha / "hia-release-set"
            package_ref = {"path": str(package_path), **{key: subject["collection"][key]
                                                       for key in ("bytes", "sha256")}}
            verifier_row = subject["native_read_only_observations"]["collection_verifier"]
            verifier_ref = {"path": str(verifier_path), **{key: verifier_row[key] for key in ("bytes", "sha256")}}
            requests.extend([(name + "/store.hiapack", package_ref, MAX_PACKAGE),
                             (name + "/hia-release-set", verifier_ref, 2 << 20),
                             (name + "/native-worker-install.stdout", selected["receipt"], 1 << 20),
                             (name + "/SUBJECT.json", selected["subject"], 1 << 20),
                             (name + "/INSTALLATION_REPORT.json", installed["admitted"]["original_report"], 64 << 20),
                             (name + "/INSTALLATION_INPUT.json", installed["admitted"]["original_input"], 64 << 20),
                             (name + "/FULL37_REPORT.json", selected["full37"], 64 << 20),
                             (name + "/METADATA_REPORT.json", selected["metadata"]["report"], 4 << 20)])
            for key, row in installed["report"]["owner_files"].items():
                need(re.fullmatch("[A-Za-z0-9_]+", key), "unexpected original installation owner member name")
                requests.append((name + "/installation-owner/" + key + ".bin", row, 64 << 20))
            full37_report = self.d.document(self.held.pinned(selected["full37"]))
            for key, row in full37_report["owner_files"].items():
                need(re.fullmatch("[A-Za-z0-9_]+", key), "unexpected original full37 owner member name")
                requests.append((name + "/full37-owner/" + key + ".bin", row, 64 << 20))
            manifest["releases"][name] = {"package": package_ref, "verifier": verifier_ref,
                "original_installation": installed["admitted"]["original_report"],
                "original_full37": selected["full37"],
                "native_receipt": selected["receipt"], "metadata_subject": selected["subject"],
                "collection_install_stdin_member": name + "/store.hiapack",
                "collection_install_argv": [name + "/hia-release-set", "install",
                                            "<fresh-ordinary-depot>", package_sha],
                "worker_installation_not_replaced_by_collection_install": True}
        need(len({name for name, _, _ in requests}) == len(requests), "duplicate fixed bundle member")
        total = 0
        with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            for name, reference, limit in requests:
                check(self.deadline)
                need(0 <= reference["bytes"] <= limit and total + reference["bytes"] <= MAX_BUNDLE,
                     "explicit installation bundle byte bound exceeded")
                path = canonical(reference["path"])
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
                before = native(os.fstat(fd))
                try:
                    need(stat.S_ISREG(before["st_mode"]) and before["st_nlink"] == 1
                         and before["st_uid"] in (0, os.geteuid()) and not before["st_mode"] & 0o7022
                         and before["st_size"] == reference["bytes"] and native(path.lstat()) == before,
                         "bundle member physical custody differs")
                    count = 0
                    sha = hashlib.sha256()
                    with archive.open(name, "w", force_zip64=True) as destination:
                        while count < reference["bytes"]:
                            check(self.deadline)
                            part = os.read(fd, min(1 << 20, reference["bytes"] - count))
                            need(bool(part), "bundle member ended early")
                            need(destination.write(part) == len(part), "bundle short write")
                            sha.update(part)
                            count += len(part)
                    need(not os.read(fd, 1) and sha.hexdigest() == reference["sha256"]
                         and native(os.fstat(fd)) == before == native(path.lstat()),
                         "full bundle member bytes/native9 changed")
                    members.append({"member": name, **reference, "native9": before})
                    total += count
                finally:
                    os.close(fd)
            manifest["members"] = members
            manifest_raw = wire(manifest)
            need(total + len(manifest_raw) <= MAX_BUNDLE, "bundle manifest exceeds total bound")
            archive.writestr("MANIFEST.json", manifest_raw)
        os.chmod(target, 0o400)
        verify = []
        with zipfile.ZipFile(target) as archive:
            need(archive.namelist() == [row["member"] for row in members] + ["MANIFEST.json"],
                 "complete bundle member order differs")
            expected = {row["member"]: row for row in members}
            expected["MANIFEST.json"] = pin(manifest_raw)
            for info in archive.infolist():
                check(self.deadline)
                need(not info.is_dir() and info.file_size == expected[info.filename]["bytes"],
                     "bundle extent changed")
                count, sha = 0, hashlib.sha256()
                with archive.open(info) as stream:
                    while True:
                        check(self.deadline)
                        part = stream.read(1 << 20)
                        if not part:
                            break
                        count += len(part)
                        sha.update(part)
                need(count == info.file_size and sha.hexdigest() == expected[info.filename]["sha256"],
                     "complete bundle member CRC/SHA readback differs")
                verify.append({"name": info.filename, "bytes": count,
                               "sha256": sha.hexdigest(), "crc32": info.CRC})
        whole = hashlib.sha256()
        with target.open("rb") as stream:
            before = native(os.fstat(stream.fileno()))
            count = 0
            while True:
                check(self.deadline)
                part = stream.read(1 << 20)
                if not part:
                    break
                count += len(part)
                need(count <= MAX_BUNDLE + (1 << 20), "bundle ZIP transport extent exceeded")
                whole.update(part)
            need(native(os.fstat(stream.fileno())) == before == native(target.lstat()),
                 "bundle archive changed during full readback")
        return {"path": str(target), "bytes": count, "sha256": whole.hexdigest(),
                "native9": before, "members": verify,
                "manifest": save(self.output / "INSTALLABLE_AB_MANIFEST.json", manifest_raw),
                "archive_full_crc_and_sha_rechecked": True,
                "operator_installation_inputs_only": True, "portable_authority": False}

    def consume(self):
        need(self.args.worker_material is not None and self.args.worker_material_sha256 is not None
             and self.args.business_output is not None and self.args.campaign,
             "actual Worker material, full SHA, output and campaign required")
        raw = self.held.read(canonical(self.args.worker_material), 16 << 20)
        need(digest(raw) == self.args.worker_material_sha256, "complete Worker material SHA differs")
        material = self.d.document(raw)
        need(material["schema"] == SCHEMA + ".worker-material"
             and material["status"] == "PREPARED_NOT_BUSINESS_QUALIFIED"
             and material["ready_for_business"] is False and material["cloud_bundle_only"] is False
             and material["core"] == self.binding["core"] and material["runtime"] == self.binding["runtime"]
             and material["producer_source"] == self.binding["sources"]
             and material["installation_relocated"] is False
             and material["portable_authority"] is False
             and material["business_lease_created"] is False
             and material["original_business_job_keys"] == [],
             "Worker material does not bind the same actual unexecuted pair/profile")
        authority = material["authority"]
        output = canonical(self.args.business_output, False)
        need(str(output) == authority["controller_output"] and output.parent.is_dir()
             and not output.exists() and not Path(str(output) + ".controller-state").exists(),
             "consumer must retain the actual fresh authority-bound controller output")
        observer = load_module(self.bundle / "selected_connected_business.py",
            self.binding["sources"]["selected_connected_business.py"], "_selected_bridge_business")
        observer._DEADLINE_NS = self.deadline
        observer.load_original_preparation(self.runtime)
        # No remote subject/config/receipt is rewritten. The material carries the
        # exact original bytes for two small controller configuration files.
        configs, local_configs = {}, {}
        for name in ("a", "b"):
            selected = material["releases"][name]
            encoded = selected.get("controller_configuration_utf8")
            need(type(encoded) is str, "producer did not retain complete actual controller config bytes")
            config_raw = encoded.encode("utf-8")
            need(pin(config_raw) == {key: selected["config"][key] for key in ("bytes", "sha256")},
                 "complete actual controller configuration differs")
            local_configs[name] = save(self.output / ("config-" + name + ".json"), config_raw)
            configs[name] = self.d.document(config_raw)
        _, host = observer.validate_pair(configs, output, Path(authority["remote_root"]))
        ssh_config = canonical(host["ssh_config_file"])
        self.held.read(ssh_config, 1 << 20)
        policy, _ = self.command("actual-controller-ssh-policy",
            [*observer.gate.ssh_argv(host)[:1], "-G", *observer.gate.ssh_argv(host)[1:]], 15)
        controller_identity = observer.gate.host_identity()
        # Fresh read-only preflight binds the actual SSH target to the actual
        # producer host. The business child repeats its original distinct-host gate.
        observer.gate.distinct_hosts(controller_identity, material["actual_worker_identity"],
                                     policy.decode("utf-8"))
        remote_command = [material["observation_python"], "-I", "-S", "-B", "-c",
                          observer.REMOTE_PREREQUISITES]
        remote_raw, _ = self.command("actual-worker-identity",
            [*observer.gate.ssh_argv(host), shlex.join(remote_command)], 45,
            input_raw=wire({"source": material["worker_source"],
                           "revision": self.binding["core"]["head"],
                           "root": authority["remote_root"]}))
        remote_actual = self.d.document(remote_raw)
        need(remote_actual["identity"] == material["actual_worker_identity"]
             and remote_actual["source"] == self.binding["core"]["head"]
             and remote_actual["tree"] == self.binding["core"]["tree"],
             "fresh actual Worker host/source differs from original producer")
        observer.gate.distinct_hosts(controller_identity, remote_actual["identity"],
                                     policy.decode("utf-8"))
        self.report["preliminary_distinct_host_observation"] = {
            "controller": controller_identity, "worker_producer": material["actual_worker_identity"],
            "actual_worker": remote_actual, "consumer_must_recheck": True}
        binary = self.runtime_report["actual_runtime_binary"]
        original_build = self.cargo["build"]
        relation = self.wrapper.binary_recheck(original_build["binary_transport"], self.held, self.deadline)
        need(self.d.raw_pin(relation) == binary == original_build["binary"],
             "controller must use the actual completed same-source Cargo ELF")
        catalog_path = self.core / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        catalog_raw = self.held.read(catalog_path, 4 << 20)
        need(catalog_raw == self.held.read(self.runtime / "src/mcp/hia_tool_catalog.json", 4 << 20),
             "actual current controller catalog differs")
        check(self.deadline)
        started = time.monotonic_ns()
        business_deadline = started + BUSINESS_SECONDS * 1_000_000_000
        need(business_deadline + CLEANUP_SECONDS * 1_000_000_000 < self.deadline,
             "the unchanged complete10800/+3 window does not fit this new whole11400 envelope")
        argv = [sys.executable, "-I", "-B", str(self.bundle / "selected_connected_business.py"),
                "--runtime", binary["path"], "--runtime-sha256", binary["sha256"],
                "--runtime-source", str(self.runtime), "--runtime-revision", self.binding["runtime"]["head"],
                "--hepta", str(self.core), "--hepta-revision", self.binding["core"]["head"],
                "--catalog", str(catalog_path), "--catalog-sha256", digest(catalog_raw),
                "--config-a", local_configs["a"]["path"], "--config-b", local_configs["b"]["path"],
                "--output", str(output), "--remote-root", authority["remote_root"],
                "--worker-source", material["worker_source"], "--worker-revision", material["core"]["head"],
                "--receipt-a", material["releases"]["a"]["receipt"]["path"],
                "--receipt-b", material["releases"]["b"]["receipt"]["path"],
                "--observation-python", material["observation_python"], "--campaign", self.args.campaign,
                "--profile", BUSINESS_PROFILE, "--deadline-ns", str(business_deadline)]
        _, command = self.command("complete-selected-business", argv, BUSINESS_SECONDS,
            cwd=self.core, absolute_deadline=business_deadline)
        report_raw = self.held.read(output / "report.json", 64 << 20)
        final_raw = self.held.read(output / "FINAL.json", 1 << 20)
        report, final = self.d.document(report_raw), self.d.document(final_raw)
        admit_business_terminal(report, final, command, report_raw, remote_actual,
                                business_deadline, time.monotonic_ns())
        self.report["actual_business"] = {"report": pin(report_raw, output / "report.json"),
            "final": pin(final_raw, output / "FINAL.json"), "command": command,
            "fresh_remote_identity": report["remote_before"]["identity"],
            "selected_original_owner_keys": report["original_owner_keys"],
            "scope": report["scope"]}
        self.report["status"] = "PASS_ACTUAL_SELECTED_BUSINESS"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--mode", required=True, choices=("produce", "consume"))
    for name in ("bundle", "binding", "chain", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--authority", type=Path)
    parser.add_argument("--same-runner-bundle", action="store_true")
    parser.add_argument("--worker-material", type=Path)
    parser.add_argument("--worker-material-sha256")
    parser.add_argument("--business-output", type=Path)
    parser.add_argument("--campaign")
    args = parser.parse_args()
    os.umask(0o077)
    bridge = Bridge(args)
    try:
        bridge.setup()
        if args.mode == "produce":
            need((args.authority is not None) != args.same_runner_bundle,
                 "select exactly one explicit real operator authority or same-runner bundle")
            bridge.produce()
        else:
            bridge.consume()
    except BaseException as error:
        bridge.report.update(status="FAIL", error={"type": type(error).__name__,
            "message": str(error), "traceback": traceback.format_exc()})
    finally:
        bridge.close()
        bridge.report["finished_ns"] = time.monotonic_ns()
        if bridge.report["closure"] or bridge.report["finished_ns"] >= bridge.deadline:
            bridge.report["status"] = "FAIL"
        report_ref = save(bridge.output / "REPORT.json", wire(bridge.report))
    final = {"schema": SCHEMA + ".final", "status": bridge.report["status"],
             "report": report_ref, "deadline_ns": bridge.deadline,
             "final_ns": time.monotonic_ns(), "closure": bridge.report["closure"],
             "actual_process_rc_zero_also_required": True}
    if final["final_ns"] >= bridge.deadline:
        final["status"] = "FAIL"
    save(bridge.output / "FINAL.json", wire(final))
    passed = final["status"] in {"PASS_REAL_INSTALLATION_INPUTS_ONLY", "PASS_ACTUAL_SELECTED_BUSINESS"}
    print(json.dumps({"status": final["status"], "report": report_ref,
                      "returned_ns": time.monotonic_ns(), "deadline_ns": bridge.deadline}, sort_keys=True), flush=True)
    return 0 if passed and time.monotonic_ns() < bridge.deadline else 1


if __name__ == "__main__":
    raise SystemExit(main())
