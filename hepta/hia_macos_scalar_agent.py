"""The finite ordinary Mac mode of the canonical HIA Agent service.

Selection and its exact request response use the library's real AgentStore
connection and selection transaction. The one-request worker serializes no
lease; each invocation retains the real generation until its guardian closes.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
import threading
import time
import uuid

from .hia_agent_contract import VERSION, catalog, installation_manifest, validate
from .hia_agent_store import AgentStore, AgentRejected, decode_data, digest, keys, reject, uint64, wire
from .hia_macos_scalar_profile import (MODE, TOOL, COMMON_TOOLS, ACTIONS,
    SELECTION_ACTIONS, MAX_PREPARE_SECONDS, MAX_NATIVE_MS, MAX_GENERATION, declaration)
from .hia_macos_scalar_scope import selected_macos_scalar_execution
from .hia_macos_scalar_slots import MacOSScalarSlotRuntime, _directory
from .hia_multiversion import PublicationCancellation


class _Lease:
    """SDK-only reference; no worker envelope can reconstruct it."""
    def __init__(self, owner, lease):
        self._owner, self._lease = owner, lease

    @property
    def info(self):
        return self._lease.info

    def call(self, function, arguments, *, timeout_ms=MAX_NATIVE_MS):
        return self._lease.call(function, arguments, timeout_ms=timeout_ms)

    def close(self):
        primary = None
        try:
            self._lease.close()
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                self._owner._finish_close()
            except BaseException as close_error:
                if primary is None:
                    raise
                primary.add_note("Agent store close also failed: " + repr(close_error))

    def __enter__(self):
        return self

    def __exit__(self, kind, primary, traceback):
        try:
            self.close()
        except BaseException as close_error:
            if primary is None:
                raise
            primary.add_note("Agent lease close also failed: " + repr(close_error))

    def __copy__(self):
        raise TypeError("Mac Agent lease is a process owner, not serializable data")

    def __deepcopy__(self, memo):
        return self.__copy__()


class MacOSScalarAgent:
    def __init__(self, service, root, artifact_roots, selection):
        self.service, self.selection = service, selection
        self.pid, self.thread = os.getpid(), threading.get_ident()
        self.lock = threading.RLock()
        self.runtime = None
        self.closed = self.faulted = self.store_closed = False
        self.pending_response = None
        self.key = self.request_digest = self.request_id = self.action = None
        selection.check_selection()
        service.catalog, service.catalog_sha256 = catalog(execution_mode=MODE)
        service.tools = {row["name"]: row for row in service.catalog["tools"]}
        if TOOL not in service.tools:
            reject("E_HIA_CATALOG_STALE", "ordinary Mac tool projection has not been generated")
        service.identities = installation_manifest(execution_mode=MODE)
        service.store = self.store = AgentStore(root)
        try:
            _directory(self.store.root)
            service.artifact_roots = tuple(Path(p).absolute().resolve(strict=True) for p in artifact_roots)
            if any(not p.is_dir() for p in service.artifact_roots):
                reject("E_HIA_PROFILE", "configured artifact roots must be directories")
            self.capability = declaration()
            self.profile, self.profile_artifact = self.store.profile(MODE, self.capability)
            artifact_body = {"schema": "hepta.hia.artifact-profile.v1",
                             "root_scope": "configured immutable input capture",
                             "max_artifact_bytes": 64 << 20, "execution_authority": False}
            artifact_profile, artifact_ref = self.store.profile("hia.artifact.immutable.v1", artifact_body)
            service.profiles = {"artifact": artifact_profile, "backend": self.profile}
            service.profile_artifacts = {"artifact": artifact_ref, "backend": self.profile_artifact}
            self.catalog_ref = self.store.json(service.catalog, "tool-catalog")
            from .hia_language_registry import language_registry
            self.registry = language_registry()
            self.registry_ref = self.store.json(self.registry, "language-registry")
            self.manifest = self.store.json({
                "schema": "hepta.hia.agent.macos-scalar-manifest.v1",
                "implementation": service.identities,
                "catalog_sha256": service.catalog_sha256,
                "selected_capabilities": {"execution_mode": MODE,
                    "registry_sha256": self.registry["registry_sha256"],
                    "declaration": self.capability, "operator": selection.description(),
                    "profile": self.profile, "profile_artifact": self.profile_artifact},
                "supported_tools": [*COMMON_TOOLS, TOOL],
                "unsupported_tools": [row["name"] for row in catalog()[0]["tools"]
                                      if row["name"] not in self.capability["agent"]["catalog_tools"]],
                "ordinary_sdk": "ScalarMultiversionRuntime.open_macos",
                "worker_is_mcp": False, "mcp_adapter_qualification_inherited": False,
            }, "manifest")
        except BaseException as primary:
            try:
                self.store.close()
            except BaseException as close_error:
                primary.add_note("Agent construction cleanup also failed: " + repr(close_error))
            raise

    def _check(self):
        if (self.closed or self.faulted or self.store_closed or self.pid != os.getpid()
                or self.thread != threading.get_ident()
                or selected_macos_scalar_execution() is not self.selection):
            reject("E_HIA_MACOS_SCOPE", "Mac Agent owner changed or needs explicit close and recovery",
                   retry_action="stop")
        self.selection.check_selection()
        if installation_manifest(execution_mode=MODE) != self.service.identities:
            reject("E_HIA_IMPLEMENTATION_STALE", "installed implementation changed")
        root = self.store.database.lstat()
        if root.st_nlink != 1 or (root.st_dev, root.st_ino) != self.store.database_identity:
            reject("E_HIA_STORE", "actual shared journal identity changed")

    def _observed_state(self):
        """Read original state/record validators without issuing an image owner."""
        tables = self.store.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='macos_scalar_state'").fetchall()
        if not tables:
            return None
        reader = object.__new__(MacOSScalarSlotRuntime)
        reader._store = self.store
        state = reader._read_state()
        reader._validate_state(state)
        from . import hia_macos_scalar_execution as execution
        if (state["installation"] != self.service.identities
                or state["root_identity"] != _directory(self.store.root)[1]
                or state["sdk"] != str(self.selection.sdk)):
            reject("E_HIA_MACOS_STATE", "retained state belongs to a different installation")
        raw, physical = execution._capture(self.store.root / "macos-owner.lock", 65536)
        if state["lock_identity"] != {"physical": list(physical), "bytes": len(raw),
                                      "sha256": sha256(raw).hexdigest()}:
            reject("E_HIA_MACOS_STATE", "retained owner-lock identity changed")
        for row in state["versions"]:
            reader._read_record(row)
        return state

    def _result(self, state, *, receipt=None, native_result=None):
        row = None if state is None else next(r for r in state["versions"]
                                              if r["generation"] == state["current"])
        return {"execution_mode": MODE, "action": self.action,
                "state": "uninstalled" if state is None else "selected",
                "current": None if state is None else {
                    "generation": str(state["current"]), "epoch": str(state["epoch"])},
                "core_sha256": None if row is None else row["core"]["sha256"],
                "image_sha256": None if row is None else row["image"]["sha256"],
                "receipt": receipt, "native_result": None if native_result is None else str(native_result),
                "native_termination_confirmed": native_result is not None,
                "selection_and_journal_atomic": True, "external_lease_serialized": False}

    def _envelope(self, result, tool=TOOL):
        response = {"contract_version": VERSION, "request_id": self.request_id,
                    "status": "completed", "result": result}
        validate(response, self.service.tools[tool]["outputSchema"], "result")
        return response

    def _journal(self, response):
        if not self.store.db.in_transaction:
            raise RuntimeError("request completion requires the actual selection/journal transaction")
        encoded = wire(response).decode()
        count = self.store.db.execute(
            "UPDATE requests SET state='completed',response=? "
            "WHERE key=? AND digest=? AND state='running'",
            (encoded, self.key, self.request_digest)).rowcount
        if count != 1:
            reject("E_HIA_REQUEST_CONFLICT", "request intent changed before terminal commit")
        self.pending_response = response

    def _selection_commit(self, state, generation):
        if self.runtime is not None and self.runtime._store is not self.store:
            raise RuntimeError("selection and journal do not share the actual AgentStore")
        self.commit_entered = True
        self._journal(self._envelope(self._result(state, receipt=generation.record["build"])))
        # The library also retains its own preparation/publication deadline.
        # A duration passed into it must never extend this Agent request's
        # original absolute deadline, including the complete journal write.
        self._remaining(self.accept_deadline)

    def _program(self, args):
        raw, _ = self.store.get(args["program"])
        if args["format"] == "core-json":
            from .hia_agent_service import _admit_raw_core_artifact
            program, _ = _admit_raw_core_artifact(raw, args["program"], "agent_program")
        else:
            from .hia_agent_assembly import (declared_assembly_header,
                assemble_program_with_map, HIAAssemblyRejected)
            if declared_assembly_header(raw) != args["format"]:
                reject("E_HIA_ASSEMBLY_FORMAT", "declared assembly format differs from its source header")
            try:
                program, mapping = assemble_program_with_map(raw, source_name=args["program"]["uri"])
            except HIAAssemblyRejected as exc:
                from .hia_diagnostics import assembly_rejection
                exc.pending_assembly_diagnostic = assembly_rejection(exc, source_artifact=args["program"])
                raise
        # The ordinary owner re-verifies the same canonical Core and applies
        # its unchanged finite object and proof admissions.
        return program.canonical_bytes

    def _remaining(self, deadline):
        value = deadline - time.monotonic()
        if value <= 0:
            reject("E_HIA_MACOS_DEADLINE", "original operation deadline exhausted")
        return min(value, MAX_PREPARE_SECONDS)

    def _restore(self, deadline):
        if self.runtime is None:
            self.runtime = MacOSScalarSlotRuntime.recover(
                self.store.root, clang=self.selection.clang, sdk=self.selection.sdk,
                timeout_seconds=self._remaining(deadline), _shared_store=self.store)
        self.runtime._owner()
        self._remaining(deadline)
        return self.runtime

    def _expected(self, args, state):
        if state is None:
            reject("E_HIA_MACOS_STATE", "no completed ordinary installation")
        expected = args["expected_current"]
        if (uint64(expected["generation"], "generation"), uint64(expected["epoch"], "epoch")) != (
                state["current"], state["epoch"]):
            reject("E_HIA_MACOS_CAS", "stale generation or selection epoch")
        if state["current"] > MAX_GENERATION or state["epoch"] > MAX_GENERATION:
            reject("E_HIA_MACOS_CAS", "generation exceeds the ordinary slot domain")

    def _install(self, args):
        deadline = time.monotonic() + args["max_prepare_ms"] / 1000
        self.accept_deadline = deadline
        source = self._program(args)
        self.runtime = MacOSScalarSlotRuntime.install(source, self.store.root,
            clang=self.selection.clang, sdk=self.selection.sdk,
            max_live_generations=args["max_live_generations"],
            timeout_seconds=self._remaining(deadline), _shared_store=self.store,
            _commit_hook=self._selection_commit)
        self.runtime._commit_hook = None
        return self.pending_response

    def _publish(self, args):
        deadline = time.monotonic() + args["max_prepare_ms"] / 1000
        self.accept_deadline = deadline
        state = self._observed_state()
        self._expected(args, state)
        source = self._program(args)
        runtime = self._restore(deadline)
        runtime._commit_hook = self._selection_commit
        try:
            runtime.publish_if_current(source, state["current"], expected_epoch=state["epoch"],
                max_prepare_ns=int(self._remaining(deadline) * 1_000_000_000),
                cancellation=PublicationCancellation())
        finally:
            runtime._commit_hook = None
        return self.pending_response

    def _rollback(self, args):
        deadline = time.monotonic() + MAX_PREPARE_SECONDS
        self.accept_deadline = deadline
        state = self._observed_state()
        self._expected(args, state)
        runtime = self._restore(deadline)
        runtime._commit_hook = self._selection_commit
        try:
            runtime.rollback(expected_generation=state["current"], expected_epoch=state["epoch"])
        finally:
            runtime._commit_hook = None
        return self.pending_response or self._envelope(self._result(runtime._state))

    def _invoke(self, args):
        restore_deadline = time.monotonic() + args["max_prepare_ms"] / 1000
        state = self._observed_state()
        self._expected(args, state)
        runtime = self._restore(restore_deadline)
        deadline = time.monotonic() + args["timeout_ms"] / 1000
        self.accept_deadline = deadline
        with runtime.lease() as lease:
            if lease.info.generation != state["current"]:
                reject("E_HIA_MACOS_CAS", "selected generation changed before invocation")
            values = [uint64(value, "argument") for value in args["arguments"]]
            self.effect_possible = True
            value = lease.call(args["function"], values, timeout_ms=args["timeout_ms"])
        invocation = next(row for row in reversed(runtime._events) if row["event"] == "invoke")
        response = self._envelope(self._result(runtime._state, receipt=invocation["receipt"], native_result=value))
        with self.store.transaction():
            self._journal(response)
            self._remaining(deadline)
        return response

    def _recover(self, args):
        if self.runtime is not None:
            reject("E_HIA_MACOS_STATE", "fresh recovery requires a new service owner")
        deadline = time.monotonic() + args["max_prepare_ms"] / 1000
        self.accept_deadline = deadline
        runtime = self._restore(deadline)
        response = self._envelope(self._result(runtime._state))
        self._remaining(deadline)
        return response

    def _status(self, args):
        with self.store.transaction():
            response = self._envelope(self._result(self._observed_state()))
            self._journal(response)
        return response

    def _describe(self, args):
        if "cursor" in args:
            reject("E_HIA_CURSOR", "the finite Mac declaration has no further discovery page")
        if args.get("backend_profile", MODE) != MODE:
            reject("E_HIA_UNSUPPORTED", "requested backend is not the explicitly selected Mac mode",
                   retry_action="choose_supported_profile")
        from .hia_opcodes import opcode_catalog
        schema = args.get("language_schema", self.capability["producer"]["core_schemas"][0])
        language, language_ref = self.store.profile(schema, opcode_catalog(schema))
        result = {"catalog_sha256": self.service.catalog_sha256, "manifest": self.manifest,
                  "language_catalogs": [language], "backend_profiles": [self.profile],
                  "artifact_profiles": [self.service.profiles["artifact"]],
                  "resources": [self.profile_artifact, self.registry_ref, self.catalog_ref, language_ref],
                  "next_cursor": None}
        if "observation_key" in args:
            result["observation_key"] = args["observation_key"]
        return result

    def call(self, tool, arguments):
        with self.lock:
            began = time.monotonic_ns()
            reserved = False
            self.pending_response = None
            self.effect_possible = self.commit_entered = False
            self.accept_deadline = None
            self.action = self.key = self.request_digest = None
            self.request_id = "unadmitted-" + uuid.uuid4().hex
            try:
                self._check()
                arguments = decode_data(wire(arguments))
                self.request_digest = digest({"tool": tool, "arguments": arguments,
                    "macos_execution_backend": self.service.identities["backend_sha256"]})
                self.request_id = "r-" + self.request_digest
                if tool == "hia_resource_read":
                    keys(arguments, ("uri",), ("max_bytes",), "resource read")
                    arguments = {"catalog_sha256": self.service.catalog_sha256,
                        "artifact": self.store.resolve_uri(arguments["uri"]),
                        "max_bytes": arguments.get("max_bytes", 65536)}
                    tool = "hia_read"
                if tool not in self.service.tools:
                    reject("E_HIA_TOOL", "unknown HIA tool")
                key_field = "observation_key" if tool == "hia_describe" else "request_key"
                candidate_key = arguments.get(key_field) if type(arguments) is dict else None
                if candidate_key is not None:
                    if not (type(candidate_key) is str and candidate_key.isascii()
                            and 1 <= len(candidate_key) <= 192 and candidate_key[0].isalnum()
                            and all(c.isalnum() or c in "_.:/-" for c in candidate_key)):
                        reject("E_HIA_REQUEST_KEY", "one complete ASCII request identifier required")
                    self.key = digest({"tool": tool, key_field: candidate_key})
                    with self.store.transaction():
                        prior = self.store.db.execute("SELECT * FROM requests WHERE key=?", (self.key,)).fetchone()
                        if prior is not None:
                            if prior["digest"] != self.request_digest:
                                reject("E_HIA_REQUEST_CONFLICT", "request key is bound to other arguments or mode")
                            if prior["state"] != "completed":
                                reject("E_HIA_REQUEST_UNKNOWN", "original intent has no confirmed terminal result",
                                       retry_action="observe_original")
                            cached = decode_data(prior["response"])
                            validate(cached, self.service.tools[tool]["outputSchema"], "retained result")
                            if tool == TOOL and cached["status"] == "completed":
                                ref = cached["result"]["receipt"]
                                if ref is not None:
                                    self.store.get(ref)
                            self.pending_response = cached
                            self._record_cost(tool, began)
                            self._check()
                            return decode_data(wire(cached))
                        self.store.db.execute("INSERT INTO requests VALUES (?,?,?,?,?,?)",
                            (self.key, self.request_digest, tool, "running", None, str(time.time_ns())))
                        reserved = True
                validate(arguments, self.service.tools[tool]["inputSchema"])
                if tool != "hia_describe" and arguments["catalog_sha256"] != self.service.catalog_sha256:
                    reject("E_HIA_CATALOG_STALE", "tool catalog differs from the actual generated projection")
                if tool not in (*self.capability["agent"]["common_tools"], self.capability["agent"]["tool"]):
                    reject("E_HIA_UNSUPPORTED", "the selected ordinary Mac mode does not implement this tool",
                           retry_action="choose_supported_profile")
                if tool == TOOL:
                    self.store.check_profile(arguments["execution_profile"], self.profile)
                    self.action = arguments["action"]
                    if self.action not in self.capability["agent"]["actions"]:
                        reject("E_HIA_UNSUPPORTED", "operation is not declared for the selected execution mode")
                    response = getattr(self, "_" + self.action)(arguments)
                else:
                    result = (self._describe(arguments) if tool == "hia_describe"
                              else getattr(self.service, "_" + tool)(arguments))
                    response = self._envelope(result, tool)
                if reserved:
                    if self.pending_response is None:
                        with self.store.transaction():
                            self._journal(response)
                    if self.store.db.in_transaction:
                        raise RuntimeError("terminal journal was not committed")
                    prior = self.store.db.execute("SELECT state,response FROM requests WHERE key=?", (self.key,)).fetchone()
                    if prior is None or prior["state"] != "completed" or prior["response"] != wire(response).decode():
                        raise RuntimeError("terminal response differs from the actual committed journal")
                self._record_cost(tool, began)
                self._check()
                detached = decode_data(wire(response))
                if self.accept_deadline is not None:
                    self._remaining(self.accept_deadline)
                return detached
            except (ValueError, TypeError, OSError, OverflowError, RecursionError, sqlite3.Error, RuntimeError) as error:
                if self.store_closed or self.pid != os.getpid() or self.thread != threading.get_ident():
                    return self.service._error(self.request_id, error)
                uncertain = (self.store.db.in_transaction or self.pending_response is not None
                             or self.effect_possible or self.commit_entered
                             or self.runtime is not None and self.runtime._faulted)
                if uncertain:
                    self.faulted = True
                    # Do not turn an open transaction's visible row into proof
                    # of durability, or complete an unknown native invocation.
                    failure = AgentRejected("E_HIA_REQUEST_UNKNOWN",
                        "operation outcome requires the original journal and explicit fresh recovery",
                        retry_action="observe_original")
                    failure.add_note(type(error).__name__ + ": " + str(error))
                    return self.service._error(self.request_id, failure)
                response = self.service._error(self.request_id, error)
                try:
                    if reserved:
                        with self.store.transaction():
                            self._journal(response)
                    self._record_cost(tool, began)
                except BaseException as journal_error:
                    error.add_note("request rejection journal/close also failed: " + repr(journal_error))
                    self.faulted = True
                    failure = AgentRejected("E_HIA_REQUEST_UNKNOWN",
                        "original request outcome was not attested after rejection",
                        retry_action="observe_original")
                    failure.add_note(type(error).__name__ + ": " + str(error))
                    failure.add_note("journal failure: " + repr(journal_error))
                    return self.service._error(self.request_id, failure)
                return response

    def _record_cost(self, tool, began):
        if (not self.store_closed and self.pid == os.getpid() and self.thread == threading.get_ident()
                and not self.faulted):
            self.store.db.execute(
                "INSERT INTO costs (context_id,tool,request_id,wall_ns,status,details) VALUES (?,?,?,?,?,?)",
                (None, str(tool), self.request_id, str(time.monotonic_ns() - began),
                 "observed", wire({"mode": MODE, "action": self.action}).decode()))

    def acquire_slot(self, target_slot):
        with self.lock:
            self._check()
            if target_slot != self.capability["agent"]["target_slot"]:
                reject("E_HIA_MACOS_SLOT", "this service owns only its declared ordinary slot")
            runtime = self._restore(time.monotonic() + MAX_PREPARE_SECONDS)
            return _Lease(self, runtime.lease())

    def invoke_lease(self, lease, function, arguments):
        if type(lease) is not _Lease or lease._owner is not self:
            reject("E_HIA_MACOS_LEASE", "actual current-process lease required")
        return lease.call(function, arguments)

    def release_slot(self, lease):
        if type(lease) is not _Lease or lease._owner is not self:
            reject("E_HIA_MACOS_LEASE", "actual current-process lease required")
        lease.close()

    def _finish_close(self):
        with self.lock:
            if self.closed and not self.store_closed and (self.runtime is None or self.runtime._disposed):
                self.store.close()
                self.store_closed = True

    def close(self):
        if self.pid != os.getpid():
            raise RuntimeError("forked process cannot close the original Agent owner")
        with self.lock:
            self.closed = True
            primary = None
            try:
                if self.runtime is not None:
                    self.runtime.close()
            except BaseException as error:
                primary = error
                raise
            finally:
                try:
                    self._finish_close()
                except BaseException as close_error:
                    if primary is None:
                        raise
                    primary.add_note("Agent store close also failed: " + repr(close_error))
