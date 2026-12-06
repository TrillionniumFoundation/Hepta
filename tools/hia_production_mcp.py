"""Independent production-cell adapter for the unchanged R7/D411 installation.

Admission executes the original R7 parent, package, cold-input, nineteen-role
and mode-8 readers. A cell changes only the admitted config's state_dir. The
existing R7 stdio proxy carries the actual eleven-tool service; this client
adds a single absolute cell deadline without renewing a Worker budget.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import tempfile
import threading
import time
import types

RUNTIME = "f6bfebbd3d69686d44c6914d5bf6587f66bb1369"
RUNTIME_TREE = "d7609b2323df06536f2a377127a91d26f5180ec3"
HEPTA = "411a4d71180e28af61da57d07e668673f335c651"
HEPTA_TREE = "0d027632a4f016272a422d98f392b1a02e9f54bf"
AGENT_SHA = "f31e669a8149e6bf6ac519de8d4d85b173fdd9acd9394357ddb6573cfecb6e96"
MAX_CALLS = 192
MAX_CELL_NS = 180_000_000_000
CLEANUP_NS = 30_000_000_000
LINE_LIMIT = 4 << 20
WIRE_LIMIT = 32 << 20


def require(value, message):
    if not value:
        raise ValueError("production MCP: " + message)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _new_folder(path, excluded):
    path = Path(path).absolute()
    require(path.parent.resolve(strict=True) == path.parent and not path.exists()
            and not path.is_symlink() and all(path != old and old not in path.parents for old in excluded),
            "new output must be outside the original source and acceptance inputs")
    path.mkdir(mode=0o700)
    return path


def _load_agent(runtime):
    path = runtime / "tests/hia_current_native_agent.py"
    raw = path.read_bytes()
    require(pin(raw) == {"bytes": 76839, "sha256": AGENT_SHA}, "exact original R7 Agent reader required")
    wanted = subprocess.check_output(["git", "--no-replace-objects", "-C", str(runtime),
        "show", RUNTIME + ":tests/hia_current_native_agent.py"], timeout=30)
    require(raw == wanted, "R7 Agent reader differs from the actual Git object")
    module = types.ModuleType("hia_production_original_r7_agent")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    require(module.ordinary(path, 4 << 20) == raw, "ordinary original R7 Agent reader changed")
    return module


def _state_config(original, private):
    require(type(original.get("hia_worker", {}).get("timeout_seconds")) is int
            and original["hia_worker"]["timeout_seconds"] == 120, "original Worker deadline must remain 120 s")
    config = copy.deepcopy(original)
    config["state_dir"] = str(private / "controller-state")
    require({k: v for k, v in config.items() if k != "state_dir"} ==
            {k: v for k, v in original.items() if k != "state_dir"},
            "cell configuration changed installed authority")
    return config


def _deadline(deadline_ns, max_calls):
    now = time.monotonic_ns()
    require(type(deadline_ns) is int and now < deadline_ns <= now + MAX_CELL_NS,
            "one existing absolute cell deadline of at most 180 s required")
    require(type(max_calls) is int and 1 <= max_calls <= MAX_CALLS, "exact tool-call bound required")


class ParentBinding:
    """A proof-bearing parent, not a caller-supplied command or PASS label."""

    def __init__(self, runtime, source, parent_path, parent_sha, output):
        self.started_ns = time.monotonic_ns()
        self.runtime, self.source, self.parent_path = runtime, source, parent_path
        self.output = _new_folder(output, (runtime, source, parent_path.parent))
        self.private = self.output / "private"
        self.private.mkdir(mode=0o700)
        self.agent = _load_agent(runtime)
        self.captured, self.package_digests = {}, {}
        self.report = {"schema": "hepta.hia.production-parent-admission.v1", "status": "HOLD",
            "source_tuple": {"runtime": RUNTIME, "hepta": HEPTA}, "cells": [],
            "claims": {"actual_cell_MCP_executed": False, "production_activated": False}}
        try:
            agent = self.agent
            self.common = agent.load_runtime(runtime, "hia_native_helper_mcp_integration.py", RUNTIME)
            self.consumer = agent.load_runtime(runtime, "hia_current_native_acceptance.py", RUNTIME)
            self.public = agent.load_runtime(runtime, "hia_installed_public_jobs_integration.py", RUNTIME)
            self.campaign = agent.load_runtime(runtime, "hia_current_native_campaign.py", RUNTIME)
            self.lifecycle = agent.load_runtime(runtime, "hia_current_native_lifecycle.py", RUNTIME)
            self.mode8 = agent.load_runtime(runtime, "hia_current_native_installation.py", RUNTIME)
            sources = {"runtime": self.common.source_identity(runtime, RUNTIME),
                       "hepta": self.common.source_identity(source, HEPTA)}
            require(sources == {"runtime": {"commit": RUNTIME, "tree": RUNTIME_TREE},
                                "hepta": {"commit": HEPTA, "tree": HEPTA_TREE}}, "exact R7/D411 tree tuple")
            self.report["sources"] = sources
            self.report["source_imports"] = self.common.prepare_source_imports(
                [source, runtime], self.private / "import-cache")
            sys.path.insert(0, str(source))
            from tools.hia_cold_compiler import read_cold_build_inputs
            from tools.hia_native_cold_chain import collection_members
            from jsonschema import Draft202012Validator
            self.validator = Draft202012Validator
            parent_raw = self.keep(parent_path)
            require(pin(parent_raw)["sha256"] == parent_sha, "complete parent acceptance pin differs")
            parent = self.lifecycle.validate_parent(agent.strict_json(parent_raw), RUNTIME, HEPTA)
            catalog_raw = self.keep(source / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", 1 << 20)
            self.catalog_sha = pin(catalog_raw)["sha256"]
            self.campaign.acceptance_parent(parent, sources, self.catalog_sha)
            selected_pin = self.campaign.candidate(agent.strict_json(
                self.keep(runtime / self.campaign.PIN_PATH, 1 << 20)))
            require(selected_pin["commit"] == HEPTA, "common candidate selected another source")
            self.report["catalogs"] = self.campaign.catalogs(selected_pin, catalog_raw,
                self.keep(runtime / "src/mcp/hia_tool_catalog.json", 1 << 20),
                self.keep(runtime / "deploy/contracts/hepta-hia-agent-native-v1.json", 1 << 20))
            self.report["parent"] = {"path": str(parent_path), **pin(parent_raw)}
            selected = parent["distribution_inputs"][0]
            package = self.keep(Path(selected["package"]), 512 << 20,
                                package_sha256=selected["package_sha256"])
            require(pin(package)["sha256"] == selected["package_sha256"], "actual installed package changed")
            members, _ = collection_members(package, selected["package_sha256"])
            require({name: self.consumer.content(row) for name, row in members.items()} == selected["members"],
                    "complete native package member set differs")
            self.depot = Path(selected["depot"])
            require({path.name for path in self.depot.iterdir()} == set(members), "installed depot inventory changed")
            for name, row in members.items():
                require(pin(self.keep(self.depot / name, 512 << 20, row["mode"])) == self.consumer.content(row),
                        "installed native package bytes changed")
            cold = read_cold_build_inputs(Path(selected["cold_report"]))
            require(cold.source_head == HEPTA and cold.compiler == Path(selected["compiler"]),
                    "original cold or selected compiler belongs to another source")
            for path, raw in cold.files:
                require(self.keep(path) == raw, "original cold generation input changed")
            base = agent.strict_json(self.keep(parent_path.parent / "private/input-runtime-config.json", mode=0o600))
            self.installation = parent_path.parent / "private/native-installation"
            _, self.original_config, self.manifest, self.binding = self.public.installed_binding(
                self.installation, base, catalog_raw)
            require(self.binding == parent["installed_binding"], "actual nineteen-role installation changed")
            require(len(self.binding["roles"]) == 19, "complete nineteen-role installation required")
            for name, expected in self.binding["roles"].items():
                require(pin(self.keep(Path(self.binding["controller_directory"]) / name, 2 << 20)) == expected,
                        "installed controller role differs")
            for name in ("runtime-config.json", "worker.json", "hia-agent-worker"):
                self.keep(self.installation / name)
            self.keep(self.manifest, 1 << 20)
            self.admission = self.mode8.admit_installation(acceptance=parent,
                acceptance_output=parent_path.parent, runtime=runtime, source=source,
                public=self.public, common=self.common, consumer=self.consumer,
                expected=parent["worker_installation_admission"])
            self.report["worker_installation_admission"] = self.admission
            self.report["installed_binding"] = self.binding
            self.target = self.original_config["hosts"][self.consumer.HOST]["ssh_target"]
            _state_config(self.original_config, self.private)
            self.environment = {key: value for key, value in self.common.clean_environment().items()
                if not key.startswith(("HIA_LOCAL_MCP_", "HEPTA_RUNTIME_WORKER_", "HEPTA_EFFECT_OWNER_"))}
            self.environment["PYTHONDONTWRITEBYTECODE"] = "1"
            self.service = self.depot / "hia-mcp-service"
            self.keep(self.service)
            self.keep(Path(sys.executable).resolve(strict=True), 512 << 20)
            self.tools = {row["name"]: row for row in agent.strict_json(catalog_raw)["tools"]}
            require(set(self.tools) == agent.TOOLS, "exact eleven-tool catalog required")
            self.unchanged()
            self.report["status"] = "ADMITTED_ORIGINAL_INSTALLATION"
        except BaseException as exc:
            self.report.update(status="FAIL", error={"type": type(exc).__name__, "message": str(exc)})
            raise
        finally:
            self.report["elapsed_ns"] = time.monotonic_ns() - self.started_ns
            self.agent.save(self.output / "parent-admission.json", self.report)

    def keep(self, path, maximum=64 << 20, mode=None, *, package_sha256=None):
        path = Path(path)
        if package_sha256 is None:
            raw = self.agent.ordinary(path, maximum, mode)
        else:
            raw = self.agent.selected_release_package(path, package_sha256, self.lifecycle)
            require(path not in self.package_digests or self.package_digests[path] == package_sha256,
                    "selected package authority changed")
            self.package_digests[path] = package_sha256
        require(path not in self.captured or self.captured[path] == raw, "previous complete physical input changed")
        self.captured[path] = raw
        return raw

    def unchanged(self):
        for path, raw in self.captured.items():
            actual = (self.agent.selected_release_package(path, self.package_digests[path], self.lifecycle)
                      if path in self.package_digests else self.agent.ordinary(path, max(1, len(raw))))
            require(actual == raw, "complete physical input changed: " + str(path))
        require(self.common.source_identity(self.runtime, RUNTIME) == self.report["sources"]["runtime"]
                and self.common.source_identity(self.source, HEPTA) == self.report["sources"]["hepta"],
                "common source tuple changed")

    def open_cell(self, output, absolute_deadline_ns, max_calls=MAX_CALLS):
        _deadline(absolute_deadline_ns, max_calls)
        self.unchanged()
        _deadline(absolute_deadline_ns, max_calls)
        cell = _Cell(self, output, absolute_deadline_ns, max_calls)
        self.report["cells"].append(str(cell.output))
        self.agent.save(self.output / "parent-admission.json", self.report)
        return cell


def admit_parent(runtime_root, hepta_root, parent_report, parent_sha, output, *,
                 expected_runtime_source=RUNTIME, expected_hepta_source=HEPTA):
    require(expected_runtime_source == RUNTIME and expected_hepta_source == HEPTA,
            "this independent adapter admits only the frozen R7/D411 tuple")
    require(type(parent_sha) is str and re.fullmatch("[0-9a-f]{64}", parent_sha), "exact complete parent SHA256 required")
    require(sys.platform == "linux" and os.uname().machine == "x86_64" and os.geteuid() != 0,
            "selected non-root Linux x86-64 installation host required")
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
            "production admission requires Python -I -B")
    os.umask(0o077)
    roots = [Path(path).resolve(strict=True) for path in (runtime_root, hepta_root, parent_report)]
    return ParentBinding(*roots, parent_sha, output)


class _RPCPipe:
    """Actual R7 proxy with bounded, nonblocking I/O and exact request guards."""

    def __init__(self, agent, command, *, cwd, env, descriptor, output, deadline_ns,
                 max_calls, persist, owner_program):
        self.agent, self.descriptor, self.output = agent, descriptor, output
        self.deadline_ns, self.max_calls, self.persist = deadline_ns, max_calls, persist
        self.protocol_records = []
        self.state = {"pending": {}, "seen_ids": set(), "initializing": False,
                      "tool_calls": 0, "requests": {}}
        self.counter, self.sent, self.received = 0, 0, 0
        self.pending_bytes = b""
        self.lock = threading.Lock()
        self.closed = False
        self.poisoned = False
        self.process = self.stderr_file = self.receipt = None
        self.control_read = self.control_write = None
        self.close_report = None
        self.owner_program_pin = pin(owner_program.encode())
        try:
            self.stderr_file = (output / "proxy.stderr").open("xb")
            self.receipt = tempfile.TemporaryFile(mode="w+b")
            self.control_read, self.control_write = os.pipe()
            owned = [sys.executable, "-I", "-B", "-c", owner_program,
                     str(self.control_read), str(self.receipt.fileno()), *command]
            self.process = subprocess.Popen(owned, cwd=cwd, env=env, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=self.stderr_file, bufsize=0,
                pass_fds=(self.control_read, self.receipt.fileno()), start_new_session=True)
            os.close(self.control_read)
            self.control_read = None
            os.set_blocking(self.process.stdin.fileno(), False)
            os.set_blocking(self.process.stdout.fileno(), False)
        except BaseException as exc:
            self.poisoned = True
            self.start_error = {"type": type(exc).__name__, "message": str(exc)}
            try:
                self.close(time.monotonic_ns() + CLEANUP_NS)
            except BaseException as cleanup:
                self.agent.save(output / "transport-constructor-error.json", {
                    "start_error": self.start_error, "cleanup_error": {
                        "type": type(cleanup).__name__, "message": str(cleanup)},
                    "owner_terminal_proved": False, "outer_owner_proof_required": True})
            raise
        self.initialized = None

    def initialize(self):
        require(self.initialized is None and self.counter == 0, "one actual initialization")
        self.initialized = self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "hia-production-owned-cell", "version": "1"}})
        self.notify("notifications/initialized", {})

    def remaining(self):
        left = (self.deadline_ns - time.monotonic_ns()) / 1e9
        if left <= 0:
            raise TimeoutError("original cell deadline expired; dispatched operation outcome remains unknown")
        return left

    def _write(self, message):
        raw = self.agent.encoded(message) + b"\n"
        require(len(raw) <= LINE_LIMIT + 1 and self.sent + len(raw) <= WIRE_LIMIT, "bounded original client wire")
        view = memoryview(raw)
        while view:
            wait = self.remaining()
            _, ready, _ = select.select([], [self.process.stdin], [], min(wait, 0.1))
            if not ready:
                require(self.process.poll() is None, "owned proxy exited before request completion")
                continue
            try:
                n = os.write(self.process.stdin.fileno(), view[:65536])
            except (BlockingIOError, InterruptedError):
                continue
            require(n > 0, "incomplete owned MCP write")
            view = view[n:]
            self.sent += n

    def _read(self):
        while True:
            self.remaining()
            if b"\n" in self.pending_bytes:
                line, self.pending_bytes = self.pending_bytes.split(b"\n", 1)
                require(bool(line) and len(line) <= LINE_LIMIT, "complete bounded MCP response frame")
                return self.agent.strict_json(line)
            ready, _, _ = select.select([self.process.stdout], [], [], min(self.remaining(), 0.1))
            if not ready:
                require(self.process.poll() is None, "owned proxy exited before response")
                continue
            try:
                raw = os.read(self.process.stdout.fileno(), 65536)
            except (BlockingIOError, InterruptedError):
                continue
            require(bool(raw), "MCP stream closed; dispatched operation outcome remains unknown")
            self.received += len(raw)
            require(self.received <= WIRE_LIMIT, "bounded original native wire")
            self.pending_bytes += raw
            require(len(self.pending_bytes) <= LINE_LIMIT + 65536, "bounded incomplete MCP response")

    def notify(self, method, params):
        require(not self.closed and not self.poisoned, "closed or poisoned cell transport")
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        self.agent.request_guard(message, self.descriptor, self.state)
        try:
            self._write(message)
        except BaseException:
            self.poisoned = True
            raise

    def rpc(self, method, params):
        require(not self.closed and not self.poisoned and self.lock.acquire(blocking=False),
                "closed, poisoned or concurrent cell request")
        row = None
        try:
            self.remaining()
            require(self.counter < self.max_calls + 16, "bounded total MCP request inventory")
            if method == "tools/call":
                require(self.state["tool_calls"] < self.max_calls, "original cell tool-call allowance exhausted")
            self.counter += 1
            request = {"jsonrpc": "2.0", "id": self.counter, "method": method,
                       "params": self.agent.strict_json(self.agent.encoded(params))}
            row = {"request": request, "started_ns": time.monotonic_ns(), "outcome": "NOT_DISPATCHED",
                   "responses": [], "absolute_deadline_ns": self.deadline_ns}
            self.protocol_records.append(row)
            candidate_state = copy.deepcopy(self.state)
            self.agent.request_guard(request, self.descriptor, candidate_state)
            self.state = candidate_state
            row["outcome"] = "UNKNOWN"
            self.persist(self.protocol_records)
            row["dispatch_started_ns"] = time.monotonic_ns()
            row["sent_before"] = self.sent
            self._write(request)
            row["request_bytes_written"] = self.sent - row["sent_before"]
            while True:
                response = self._read()
                row["responses"].append(response)
                self.persist(self.protocol_records)
                self.agent.response_guard(response, self.state)
                if "id" not in response:
                    continue
                require(type(response["id"]) is int and response["id"] == request["id"], "one exact pending RPC ID")
                require("error" not in response, "actual MCP JSON-RPC error: " + str(response.get("error")))
                self.remaining()
                row.update(outcome="RETURNED", ended_ns=time.monotonic_ns())
                self.persist(self.protocol_records)
                return response["result"]
        except BaseException as exc:
            if row is not None:
                if "dispatch_started_ns" in row:
                    self.poisoned = True
                    row["request_bytes_written"] = self.sent - row["sent_before"]
                row["transport_poisoned"] = self.poisoned
                row["error"] = {"type": type(exc).__name__, "message": str(exc)}
                row["ended_ns"] = time.monotonic_ns()
                self.persist(self.protocol_records)
            raise
        finally:
            self.lock.release()

    def close(self, cleanup_deadline_ns):
        # A closed interface is not a terminal process claim. An unclosed owner
        # can only be re-observed under its original deadline, never restarted.
        if self.close_report is not None:
            require(self.close_report.get("owner_terminal_proved") is True,
                    "previous owned cleanup remains unknown; outer owner proof required")
            return self.close_report.get("leader_exit_code")
        self.closed = True
        started = time.monotonic_ns()
        report = {"schema": "hepta.hia.production-transport-owner.v1", "started_ns": started,
                  "cleanup_deadline_ns": cleanup_deadline_ns, "owner_program": self.owner_program_pin,
                  "owner_terminal_proved": False, "outer_owner_proof_required": True}
        if hasattr(self, "start_error"):
            report["constructor_error"] = self.start_error
        def cancel_original_owner():
            if self.control_write is not None:
                os.close(self.control_write)
                self.control_write = None
                report["original_cancellation_pipe_closed_ns"] = time.monotonic_ns()
        try:
            if self.control_read is not None:
                os.close(self.control_read)
                self.control_read = None
            if self.process is None:
                cancel_original_owner()
                report.update(owner_terminal_proved=True, outer_owner_proof_required=False,
                              process_started=False, leader_exit_code=None)
                return None
            report.update(process_started=True, owner_pid=self.process.pid)
            if self.process.stdin is not None and not self.process.stdin.closed:
                self.process.stdin.close()
            if self.poisoned:
                cancel_original_owner()
            else:
                try:
                    left = max(0, cleanup_deadline_ns-time.monotonic_ns()) / 1e9
                    self.process.wait(timeout=min(3, left))
                except subprocess.TimeoutExpired:
                    cancel_original_owner()
            # Closing this pipe invokes the unchanged R7 owner even if this
            # observer dies. That owner retains pidfd ownership and performs
            # its original 10 s TERM + 10 s KILL + ECHILD sequence.
            cancel_original_owner()
            left = (cleanup_deadline_ns-time.monotonic_ns()) / 1e9
            if left <= 0 and self.process.poll() is None:
                raise TimeoutError("original cleanup deadline expired; original owner remains responsible")
            self.process.wait(timeout=max(0, left))
            self.receipt.seek(0)
            raw = self.receipt.read((1 << 20)+1)
            require(len(raw) <= 1 << 20, "bounded original owned-subtree receipt")
            owner = self.agent.strict_json(raw)
            report.update(owner=owner, owner_receipt=pin(raw), owner_exit_code=self.process.returncode,
                          leader_exit_code=owner.get("leader_exit_code"))
            require(owner.get("schema") == "hia.local-command-owner.v1"
                    and owner.get("owner", {}).get("pid") == self.process.pid
                    and owner.get("owner", {}).get("parent_pid") == os.getpid()
                    and self.process.returncode == 0 and owner.get("pidfd_ready") is True
                    and owner.get("subreaper_enabled") is True and owner.get("owned_tree_empty") is True
                    and owner.get("closure_proof") == "waitpid_echild"
                    and "error" not in owner and "cleanup_error" not in owner,
                    "complete original owned-subtree terminal proof required")
            report.update(owner_terminal_proved=True, outer_owner_proof_required=False)
            return owner["leader_exit_code"]
        except BaseException as exc:
            report["error"] = {"type": type(exc).__name__, "message": str(exc)}
            raise
        finally:
            cancel_original_owner()
            if self.process is None or self.process.returncode is not None:
                if self.process is not None and self.process.stdout is not None:
                    self.process.stdout.close()
                if self.stderr_file is not None:
                    self.stderr_file.flush()
                    os.fsync(self.stderr_file.fileno())
                    self.stderr_file.close()
                if self.receipt is not None:
                    self.receipt.close()
            report["ended_ns"] = time.monotonic_ns()
            report["elapsed_ns"] = report["ended_ns"] - started
            report["original_cleanup_budget_met"] = report["ended_ns"] <= cleanup_deadline_ns
            if not report["original_cleanup_budget_met"]:
                report["outer_owner_proof_required"] = True
            self.close_report = report
            self.agent.save(self.output / "transport-owner.json", report)


class _Cell:
    def __init__(self, parent, output, deadline_ns, max_calls):
        self.parent, self.agent = parent, parent.agent
        self.deadline_ns, self.max_calls = deadline_ns, max_calls
        self.output = _new_folder(output, (parent.runtime, parent.source, parent.parent_path.parent))
        self.private = self.output / "private"
        self.private.mkdir(mode=0o700)
        self.started_ns = time.monotonic_ns()
        self.transport = None
        self.closed = False
        self.control_sequence = 0
        self.report = {"schema": "hepta.hia.production-installed-cell.v1", "status": "HOLD",
            "work_started_ns": self.started_ns, "absolute_deadline_ns": deadline_ns,
            "worker_timeout_seconds": 120, "maximum_tool_calls": max_calls,
            "cleanup_allowance_ns": CLEANUP_NS, "automatic_retry": False,
            "protocol_records": [], "commands": [], "cleanup_errors": [], "original_native_jobs": {}}
        try:
            self.config = _state_config(parent.original_config, self.private)
            self.config_path = self.private / "runtime-config.json"
            self.agent.save(self.config_path, self.config)
            config_raw = self.agent.ordinary(self.config_path, 1 << 20, 0o600)
            self.profile = parent.mode8.bind_runtime_config(admission=parent.admission,
                runtime_config=self.config_path, source=parent.source, public=parent.public)
            self.namespace = self.agent.fresh_namespace(self.output, RUNTIME, HEPTA)
            self.catalog_sha = parent.catalog_sha
            self.request_prefix = self.namespace["request_prefix"]
            self.target_slot = self.namespace["target_slot"]
            command = [str(parent.service), str(self.config_path), pin(config_raw)["sha256"],
                str(parent.manifest), parent.binding["controller_manifest_sha256"]]
            self.descriptor = {"schema": "hepta.runtime.fresh-agent-proxy.v1", "command": command,
                "cwd": str(parent.source), "output": str(self.output / "proxy"),
                "service": pin(parent.keep(parent.service)),
                "bound_inputs": {str(self.config_path): pin(config_raw),
                    str(parent.manifest): pin(parent.keep(parent.manifest, 1 << 20))},
                "catalog_sha256": parent.catalog_sha, "request_prefix": self.request_prefix,
                "target_slot": self.target_slot, "namespace": self.namespace, "environment": parent.environment}
            descriptor_path = self.private / "proxy-descriptor.json"
            self.agent.save(descriptor_path, self.descriptor)
            descriptor_raw = self.agent.ordinary(descriptor_path, 1 << 20, 0o600)
            self.cell_inputs = {self.config_path: config_raw, descriptor_path: descriptor_raw}
            self.report.update(namespace=self.namespace, current_installed_profile=self.profile,
                descriptor=pin(descriptor_raw), runtime_config=pin(config_raw))
            self._persist([])
            _deadline(deadline_ns, max_calls)
            proxy = [sys.executable, "-I", "-B", str(parent.runtime / "tests/hia_current_native_agent.py"),
                "--stdio-proxy", str(descriptor_path), pin(descriptor_raw)["sha256"]]
            self.transport = _RPCPipe(self.agent, proxy, cwd=parent.source, env=parent.environment,
                descriptor=self.descriptor, output=self.output, deadline_ns=deadline_ns,
                max_calls=max_calls, persist=self._persist,
                owner_program=parent.consumer._OWNED_COMMAND_PROGRAM)
            self.transport.initialize()
            self.report["initialize"] = self.transport.initialized
            self.list_tools()
            self.report["status"] = "OPEN_ACTUAL_MCP"
            self._persist(self.transport.protocol_records)
        except BaseException as exc:
            self.report.update(status="FAIL_OPEN", error={"type": type(exc).__name__, "message": str(exc)})
            self.close(failed=True)
            raise

    @property
    def protocol_records(self):
        return copy.deepcopy(self.report["protocol_records"])

    def _persist(self, records):
        self.report["protocol_records"] = copy.deepcopy(records)
        self.report["elapsed_ns"] = time.monotonic_ns() - self.started_ns
        self.agent.save(self.output / "cell.json", self.report)

    def list_tools(self):
        require(not self.closed and self.transport is not None, "cell transport is not open")
        entries, cursors, params = [], set(), {}
        for _ in range(16):
            value = self.transport.rpc("tools/list", params)
            require(type(value) is dict and type(value.get("tools")) is list, "actual tools/list response")
            entries.extend(value["tools"])
            cursor = value.get("nextCursor")
            if not cursor:
                break
            require(type(cursor) is str and cursor not in cursors, "unique bounded actual tools cursor")
            cursors.add(cursor)
            params = {"cursor": cursor}
        else:
            raise ValueError("production MCP: tool discovery page limit exceeded")
        try:
            require(len(entries) == 11 and all(type(row) is dict and type(row.get("name")) is str for row in entries)
                    and {row["name"] for row in entries} == self.agent.TOOLS, "exact actual eleven-tool discovery")
            for row in entries:
                expected = self.parent.tools[row["name"]]
                require(all(field in row and self.parent.mode8.exact(row[field], expected[field])
                            for field in ("inputSchema", "outputSchema")),
                        "actual tool input/output schema differs from admitted catalog")
        except BaseException:
            self.transport.poisoned = True
            raise
        self.report["actual_tools"] = entries
        self._persist(self.transport.protocol_records)
        return copy.deepcopy(entries)

    def call(self, tool, args):
        require(not self.closed and self.transport is not None and not self.transport.poisoned,
                "cell transport is closed or poisoned")
        try:
            require(type(tool) is str and tool in self.agent.TOOLS and type(args) is dict,
                    "registered production tool and arguments")
            frozen = self.agent.strict_json(self.agent.encoded(args))
            self.parent.validator(self.parent.tools[tool]["inputSchema"]).validate(frozen)
            while True:
                value = self.transport.rpc("tools/call", {"name": tool, "arguments": frozen})
                response = self.agent.domain_result(value)
                self.parent.validator(self.parent.tools[tool]["outputSchema"]).validate(response)
                self.report["last_tool_response"] = {"tool": tool, "arguments": frozen, "response": response}
                self._persist(self.transport.protocol_records)
                self.transport.remaining()
                if response.get("status") != "accepted":
                    return copy.deepcopy(response)
                # Only the same original body/key is observed. Neither work nor Worker timeout is renewed.
                left = self.transport.remaining()
                time.sleep(min(0.05, left))
        except BaseException as exc:
            if self.transport.state["pending"] or (self.transport.protocol_records
                    and self.transport.protocol_records[-1].get("outcome") != "NOT_DISPATCHED"):
                self.transport.poisoned = True
            self.report.update(status="FAIL_OR_UNKNOWN", error={"type": type(exc).__name__, "message": str(exc)},
                               dispatched_outcome_must_be_reconciled=True)
            self._persist(self.transport.protocol_records)
            raise

    def _jobs(self):
        folder = Path(self.config["state_dir"]) / "jobs"
        if not folder.exists():
            return {}
        require(folder.is_dir() and not folder.is_symlink(), "original native job namespace changed")
        paths = sorted(folder.iterdir())
        require(len(paths) <= 4096 and all(path.suffix == ".json" for path in paths), "complete bounded native job inventory")
        rows = {}
        for path in paths:
            raw = self.agent.ordinary(path, 4 << 20, 0o600)
            value = self.agent.strict_json(raw)
            query = self.parent.consumer.job_query(value, self.config, self.parent.installation, self.parent.target)
            require(path.name == query["job_id"] + ".json", "original native job filename differs")
            rows[path.name] = {"pin": pin(raw), "record": value, "query": query}
        return rows

    def _native_control(self, role, query, cleanup_deadline_ns, cancelling=False):
        require(role in ("hia-job-observation", "hia-job-cancel")
                and cancelling == (role == "hia-job-cancel"), "bounded installed cleanup role")
        p = self.parent
        directory = Path(p.binding["controller_directory"])
        executable = directory / role
        require(pin(p.keep(executable, 2 << 20)) == p.binding["roles"][role], "native control role changed")
        frame = p.consumer.observation_frame(query)
        if cancelling:
            names = ("hia-worker-prepare", "hia-job-receipt")
            images = [p.keep(directory / name, 1 << 20) for name in names]
            require(all(pin(raw) == p.binding["roles"][name] for name, raw in zip(names, images)), "cancellation image changed")
            frame = p.consumer.cancellation_frame(query, *images)
        left = (cleanup_deadline_ns - time.monotonic_ns()) / 1e9
        require(left > 0, "original cleanup deadline expired; job terminal remains unknown")
        self.control_sequence += 1
        label = "native-control-" + str(self.control_sequence)
        row = p.consumer.capture_owned([executable], self.output, label, cwd=self.private,
            env={**p.environment, "PATH": "", "LANG": "C", "LC_ALL": "C"},
            timeout=min(15, left), packet=frame)
        self.report["commands"].append(row)
        self._persist(self.report["protocol_records"])
        require(row["stderr"]["bytes"] == 0, "native control emitted stderr")
        value = self.agent.strict_json(self.agent.ordinary(self.output / (label + ".stdout"), 8 << 20))
        value, verification = p.consumer.verify_native_terminal_observation(value, query, p.public)
        if verification is not None:
            row["independent_terminal_verification"] = verification
        return value

    def _reconcile(self, cancelling, cleanup_deadline_ns):
        p = self.parent
        rows = self._jobs()
        for name, row in rows.items():
            try:
                query = row["query"]
                try:
                    observed = self._native_control("hia-job-observation", query, cleanup_deadline_ns)
                except Exception:
                    if not cancelling:
                        raise
                    observed = {}
                if cancelling and observed.get("terminal_publication_confirmed") is not True:
                    row["cancellation"] = self._native_control("hia-job-cancel", query, cleanup_deadline_ns, True)
                    while observed.get("terminal_publication_confirmed") is not True:
                        require(time.monotonic_ns() < cleanup_deadline_ns, "original job remains unknown after bounded cleanup")
                        time.sleep(min(0.05, max(0, cleanup_deadline_ns - time.monotonic_ns()) / 1e9))
                        observed = self._native_control("hia-job-observation", query, cleanup_deadline_ns)
                p.public.validate_observation(observed, query["job_id"])
                remote = Path(query["job_dir"])
                request = self.agent.strict_json(self.agent.ordinary(remote / "request.json", 4 << 20, 0o600))
                require(all(request.get(key) == value for key, value in query.items()), "original remote job binding changed")
                terminal_raw = self.agent.ordinary(remote / "exit.json", 4 << 20, 0o600)
                witness = self.agent.strict_json(self.agent.ordinary(remote / "exit.witness.json", 4 << 20, 0o600))
                terminal = p.public.validate_witness(request, terminal_raw, witness, query["job_id"])
                require(terminal["exit_code"] == observed["exit_code"], "witnessed original terminal differs")
                row.update(observed=observed, terminal=pin(terminal_raw), witness=witness)
            except BaseException as exc:
                row["error"] = {"type": type(exc).__name__, "message": str(exc)}
                self.report["cleanup_errors"].append(name + ": " + str(exc))
            finally:
                self.report["original_native_jobs"] = rows
                self._persist(self.report["protocol_records"])
        return rows

    def close(self, failed=False):
        if self.closed:
            return copy.deepcopy(self.report)
        self.closed = True
        self.report["work_ended_ns"] = time.monotonic_ns()
        cleanup_started = time.monotonic_ns()
        cleanup_deadline = cleanup_started + CLEANUP_NS
        cancelling = failed or "error" in self.report or cleanup_started >= self.deadline_ns
        try:
            if self.transport is not None:
                try:
                    code = self.transport.close(cleanup_deadline)
                    self.report["proxy_returncode"] = code
                    self.report["transport_owner"] = copy.deepcopy(self.transport.close_report)
                    proxy = self.output / "proxy/proxy.json"
                    raw = self.agent.ordinary(proxy, 4 << 20, 0o600)
                    value = self.agent.strict_json(raw)
                    self.report["proxy"] = {"receipt": pin(raw), "observation": value}
                    for name, expected in value["files"].items():
                        require(pin(self.agent.ordinary(self.output / "proxy" / name, WIRE_LIMIT)) == expected,
                                "complete original proxy raw capture changed")
                    require(value["read_capture_complete"] is True, "original proxy raw capture incomplete")
                    if not cancelling:
                        require(code == 0 and value["status"] == "PASS" and value["pending_request_count"] == 0,
                                "actual native MCP did not close with complete requests")
                except BaseException as exc:
                    cancelling = True
                    self.report["transport_owner"] = copy.deepcopy(self.transport.close_report)
                    self.report["cleanup_errors"].append("transport: " + str(exc))
            if hasattr(self, "config"):
                self._reconcile(cancelling, cleanup_deadline)
            for path, raw in getattr(self, "cell_inputs", {}).items():
                require(self.agent.ordinary(path, 1 << 20, 0o600) == raw,
                        "cell changed its admitted config or proxy descriptor")
            constructor_owner = self.output / "transport-owner.json"
            if self.transport is None and constructor_owner.exists():
                self.report["transport_owner"] = self.agent.strict_json(
                    self.agent.ordinary(constructor_owner, 4 << 20, 0o600))
            self.parent.unchanged()
        except BaseException as exc:
            self.report["cleanup_errors"].append("cleanup: " + str(exc))
        finally:
            ended = time.monotonic_ns()
            self.report.update(cleanup_started_ns=cleanup_started, cleanup_ended_ns=ended,
                cleanup_elapsed_ns=ended-cleanup_started, cleanup_deadline_ns=cleanup_deadline,
                work_deadline_unchanged=self.deadline_ns == self.report["absolute_deadline_ns"],
                work_elapsed_ns=self.report["work_ended_ns"]-self.started_ns)
            if ended > cleanup_deadline:
                self.report["cleanup_errors"].append("original 30 s cleanup elapsed; terminal is not qualified")
            self.report["status"] = ("CLOSED_FAILED_OR_UNKNOWN" if cancelling or self.report["cleanup_errors"]
                                     else "CLOSED_ACTUAL_MCP_AND_ORIGINAL_JOBS")
            self._persist(self.report["protocol_records"])
        return copy.deepcopy(self.report)

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        self.close(failed=kind is not None)
