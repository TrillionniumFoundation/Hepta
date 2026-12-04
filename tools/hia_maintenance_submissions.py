"""Read four original, closed submissions before private audit inputs exist.

This reader starts no provider, MCP call, native image or task. It
requires the actual already-admitted parent and observer package, and reads
the original fixed output directories from a complete frozen forty-cell plan.
Known failures retain their costs and place in the cohort. Unknown effects,
missing provider usage or incomplete original process cleanup refuse the set.

ClosedSubmissionSet is a physical-readback capability, not a task label or
proof of decision correctness. The independent audit still has to run. No
private oracle path, expected answer or desired label is an input to this API.
All reads and callbacks share the caller's original absolute audit deadline.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
import math
from pathlib import Path
import re
import stat
import sys
import time
from types import SimpleNamespace

from tools import hia_maintenance_runner as runner
from tools import hia_maintenance_provider as provider
from tools import hia_maintenance_judge as judge
from tools import hia_maintenance_mcp as mcp
from tools import hia_maintenance_parent as parent_reader
from tools import hia_maintenance_support as support_reader
from tools.hia_maintenance_parent import ParentAdmission
from tools.hia_maintenance_support import SupportedPackage


SCHEMA = "hepta.hia.closed-maintenance-submissions.v3"
SELF = "tools/hia_maintenance_submissions.py"
VARIANTS = ("retain", "candidate.1", "candidate.2", "candidate.3")
OBJECT_LIMIT = 16 << 20
BUNDLE_LIMIT = 512 << 20
OBJECT_COUNT = 16384
_CLOSED = object()


class UnsettledSubmissions(ValueError):
    """The original set is not closed; do not read a private audit input."""


def require(condition, message):
    if not condition:
        raise UnsettledSubmissions("E_HIA_MAINTENANCE_SUBMISSIONS: " + message)


def exact_int(value, label, *, minimum=0):
    require(type(value) is int and value >= minimum, "exact nonnegative " + label)
    return value


def digest(value, label):
    return runner.digest(value, label)


class Readback:
    """Retain full-file pins and physical identities without a byte-only cache."""

    def __init__(self, deadline_ns):
        require(type(deadline_ns) is int and time.monotonic_ns() < deadline_ns,
                "the existing audit deadline is required")
        self.deadline_ns = deadline_ns
        self.rows = {}
        self.directories = {}
        self._streamed = set()

    def before(self):
        require(time.monotonic_ns() < self.deadline_ns,
                "the original audit deadline expired during submission readback")

    def read(self, reference):
        self.before()
        raw, physical = runner.read_reference(reference)
        row = {"reference": deepcopy(reference), "physical": physical}
        previous = self.rows.get(reference["path"])
        require(previous is None or previous == row, "one original file was rebound")
        self.rows[reference["path"]] = row
        self.before()
        return raw

    def observed(self, path, *, maximum=runner.LIMIT, mode=None):
        self.before()
        raw, physical = runner.read_regular(Path(path), maximum, mode)
        reference = {"path": str(path), **runner.pin(raw), "mode": stat.S_IMODE(physical[2])}
        row = {"reference": reference, "physical": physical}
        previous = self.rows.get(str(path))
        require(previous is None or previous == row, "one original output was rebound")
        self.rows[str(path)] = row
        self.before()
        return raw, deepcopy(reference)

    def verify_file(self, reference):
        """Full bounded streaming read under the same original observer clock.

        Native provider files use the pre-existing file_reference 512 MiB
        bound, not read_regular's default document size. Every byte is hashed;
        only transient 1 MiB chunks are retained. No executable is invoked.
        """
        self.before()
        runner.file_reference(reference)
        path = Path(reference["path"])
        require(path.parent.resolve(strict=True) == path.parent, "nofollow provider input ancestry")
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in {0, os.geteuid()} and not before.st_mode & 0o022
                and stat.S_IMODE(before.st_mode) == reference["mode"]
                and before.st_size == reference["bytes"], "ordinary complete provider binary identity")
            digest, remaining = sha256(), before.st_size
            while remaining:
                self.before()
                chunk = os.read(fd, min(remaining, 1 << 20))
                require(bool(chunk), "short complete provider binary")
                digest.update(chunk); remaining -= len(chunk)
            require(not os.read(fd, 1) and runner.identity(before) == runner.identity(os.fstat(fd))
                == runner.identity(path.lstat()) and digest.hexdigest() == reference["sha256"],
                "complete provider binary bytes or physical identity changed")
            row = {"reference": deepcopy(reference), "physical": runner.identity(before)}
            require(self.rows.get(str(path), row) == row, "one original provider file was rebound")
            self.rows[str(path)] = row
            self._streamed.add(str(path))
        finally:
            os.close(fd)
        self.before()
        return deepcopy(reference)

    def empty(self, path, physical):
        raw, reference = self.observed(path, maximum=0, mode=stat.S_IMODE(physical[2]))
        require(raw == b"" and self.rows[str(path)]["physical"] == physical,
                "empty original output identity changed")

    def directory(self, path):
        self.before()
        path = runner.physical_path(str(path), "original evidence directory")
        require(path.resolve(strict=True) == path, "evidence directory ancestry changed")
        info = path.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
                and not info.st_mode & 0o022, "ordinary owned original evidence directory")
        names = sorted(child.name for child in path.iterdir())
        row = {"physical": runner.identity(info), "names": names}
        require(self.directories.get(str(path), row) == row,
                "original evidence directory membership changed")
        self.directories[str(path)] = row
        self.before()
        return names

    def terminal(self):
        for path, captured in tuple(self.rows.items()):
            if path in self._streamed:
                self.verify_file(captured["reference"])
                continue
            raw, unused = self.observed(path, maximum=max(1, captured["reference"]["bytes"]),
                                        mode=captured["reference"]["mode"])
            require(runner.pin(raw) == {key: captured["reference"][key] for key in ("bytes", "sha256")},
                    "original file changed at complete terminal readback")
        for path in tuple(self.directories):
            self.directory(path)

    def binding(self):
        return {"files": deepcopy(dict(sorted(self.rows.items()))),
                "directories": deepcopy(dict(sorted(self.directories.items())))}


class Objects:
    """Every original content-addressed object is read, including rejected work."""

    def __init__(self, root, readback):
        self.root, self.readback = Path(root), readback
        self.inventory = {}
        self.owner_objects, self.build_keys = {}, []
        total = 0
        names = readback.directory(self.root / "objects")
        require(len(names) <= OBJECT_COUNT, "original evidence object count exceeded")
        for name in names:
            digest(name, "original content-addressed object")
            raw, reference = readback.observed(self.root / "objects" / name,
                                              maximum=OBJECT_LIMIT, mode=0o400)
            require(sha256(raw).hexdigest() == name, "complete original object digest differs")
            total += len(raw)
            require(total <= BUNDLE_LIMIT, "original evidence bundle bound exceeded")
            self.inventory[name] = reference
            if raw.startswith(b"{"):
                try:
                    document = runner.strict_json(raw)
                except (ValueError, UnicodeError, RecursionError):
                    document = None
                if type(document) is dict:
                    if document.get("schema") == "hepta.hia.selfhost-process-owner.v1":
                        self.owner_objects.setdefault(document.get("request_sha256"), []).append((name, document))
                    if {"variant_id", "candidate", "emitted", "program_sha256", "object_sha256",
                        "final_sha256", "final_bytes", "build_receipt_sha256"} <= set(document):
                        self.build_keys.append(name)

    def raw(self, key):
        digest(key, "original object reference")
        require(key in self.inventory, "referenced original evidence object is absent")
        reference = self.inventory[key]
        if reference["bytes"]:
            return self.readback.read(reference)
        raw, unused = self.readback.observed(reference["path"], maximum=0, mode=0o400)
        return raw

    def document(self, key):
        raw = self.raw(key)
        return runner.canonical(raw, key, "original evidence object")


def _raw_result(path, readback):
    raw, reference = readback.observed(path, mode=0o400)
    return runner.canonical(raw, reference["sha256"], "original runner result"), reference


def _raw_cell(path, readback):
    raw, reference = readback.observed(path, mode=0o400)
    value = runner.strict_json(raw)
    require(raw == runner.encoded(value) + b"\n", "original cell named receipt serialization changed")
    return value, reference, raw


def _phase_ledger(cell, objects, origin):
    costs = cell.get("costs")
    require(type(costs) is dict and costs.get("model_usage_complete") is True
            and costs.get("pending_phase") is None, "cell cost or original phase is unsettled")
    entries = costs.get("entries")
    require(type(entries) is list and entries, "original contiguous phase ledger is absent")
    cursor, charged, events = 0, 0, []
    for number, row in enumerate(entries):
        identity = "event." + str(number).zfill(4)
        require(type(row) is dict
                and set(row) == {"id", "phase", "status", "wall_ns", "model_tokens", "receipt_sha256"}
                and type(row.get("id")) is str and row["id"] == identity,
                "original phase order or summary shape differs")
        exact_int(row.get("wall_ns"), "phase summary wall")
        exact_int(row.get("model_tokens"), "phase summary model usage")
        event = objects.document(row["receipt_sha256"])
        require(type(event) is dict and set(event) == {
            "schema", "cell_id", "id", "phase", "label", "start_offset_ns", "operation_start_offset_ns",
            "original_deadline_ns", "intent_sha256", "status", "end_offset_ns", "wall_ns", "model_tokens",
            "output", "error", "nested_timings_charged_separately"}, "original phase result shape differs")
        intent = objects.document(event["intent_sha256"])
        named_intent, unused, unused_raw = _raw_cell(objects.root / (identity + ".intent.json"), objects.readback)
        named_result, unused, unused_raw = _raw_cell(objects.root / (identity + ".result.json"), objects.readback)
        require(named_intent == {"intent_sha256": event["intent_sha256"]}
                and named_result == {"receipt_sha256": row["receipt_sha256"]},
                "original named phase does not bind its complete object")
        require(type(intent) is dict and set(intent) == {
                    "schema", "cell_id", "id", "phase", "label", "start_offset_ns",
                    "operation_start_offset_ns", "original_deadline_ns"}
                and intent.get("schema") == "hepta.hia.maintenance-phase-intent.v3"
                and intent.get("cell_id") == cell["cell_id"] and intent.get("id") == identity
                and exact_int(intent.get("original_deadline_ns"), "phase original deadline") == origin["deadline_ns"]
                and event.get("schema") == "hepta.hia.maintenance-phase-result.v3"
                and all(runner.encoded(event.get(key)) == runner.encoded(value)
                        for key, value in intent.items() if key != "schema"),
                "original phase intent or owner clock differs")
        exact_int(intent.get("start_offset_ns"), "intent phase start")
        exact_int(intent.get("operation_start_offset_ns"), "intent operation start")
        require(type(event.get("label")) is str and 1 <= len(event["label"].encode()) <= 512
                and type(event.get("status")) is str
                and event["status"] in {"completed", "rejected", "failed", "timed_out", "unknown"},
                "original phase label or outcome differs")
        begin = exact_int(event.get("start_offset_ns"), "phase start")
        operation = exact_int(event.get("operation_start_offset_ns"), "operation start")
        end = exact_int(event.get("end_offset_ns"), "phase end")
        duration = exact_int(event.get("wall_ns"), "phase wall")
        tokens = exact_int(event.get("model_tokens"), "original phase model usage")
        require(begin == cursor <= operation <= end and duration == end - begin
                and event.get("nested_timings_charged_separately") is False
                and all(runner.encoded(row.get(key)) == runner.encoded(event.get(key))
                        for key in ("id", "phase", "status", "wall_ns", "model_tokens")),
                "original contiguous phase cost changed or charged a nested duration")
        require(event.get("phase") in {"setup", "discovery", "model", "search", "verification", "emission",
                                      "evaluation", "controller", "adoption", "downstream_use", "recovery", "cleanup"}
                and (event["phase"] == "model" or tokens == 0), "phase or token attribution changed")
        charged += tokens
        cursor = end
        events.append(event)
    require(entries[-1]["phase"] == "cleanup"
            and exact_int(costs.get("known_model_tokens"), "full cell model usage") == charged
            and exact_int(costs.get("measured_wall_ns"), "contiguous cell wall") == cursor,
            "terminal phase or original complete cost total differs")
    return events


def _mcp_journal(root, cell, origin, combined, readback):
    path = root / "MCP.jsonl"
    if not path.exists():
        require(cell["status"] == "failed" and type(cell.get("original_mcp_wire_calls")) is int
                and cell["original_mcp_wire_calls"] == 0,
                "original MCP journal is missing after possible dispatch")
        return {"present": False, "wire_calls": 0, "terminal_requests": []}
    raw, reference = readback.observed(path, maximum=mcp.MAX_JOURNAL, mode=0o600)
    require(raw and raw.endswith(b"\n"), "original MCP journal is partial")
    catalog = runner.strict_json(combined.catalog_raw)
    require(type(catalog) is dict and type(catalog.get("tools")) is list,
            "actual admitted catalog is malformed")
    tools = {row["name"]: row for row in catalog["tools"]}
    require(len(tools) == len(catalog["tools"]) and set(tools) == mcp.TOOLS,
            "actual catalog lost an original business schema")
    auxiliary = {row["name"]: row for row in combined.binding["auxiliary_inventory"]}
    require(all(type(name) is str and not name.startswith("hia_") for name in auxiliary)
            and len(auxiliary) == len(combined.binding["auxiliary_inventory"]),
            "actual complete auxiliary inventory differs")
    # Only the existing pure transition validator is used. No journal writer,
    # file-lock acquisition, resume constructor or transport is instantiated.
    state = SimpleNamespace(pending=None, calls=0, wire_calls=0, request_keys={},
        inputs={name: mcp.Draft202012Validator(row["inputSchema"]) for name, row in tools.items()},
        outputs={name: mcp.Draft202012Validator(row["outputSchema"]) for name, row in tools.items()})
    expected_header = {"schema": mcp.SCHEMA, "kind": "header", "boot_id": origin["boot_id"],
        "origin_ns": origin["origin_ns"], "deadline_ns": origin["deadline_ns"],
        "command": combined.command, "cwd": combined.cwd, "environment": combined.environment,
        "catalog_sha256": sha256(combined.catalog_raw).hexdigest(), "parent_binding": combined.binding}
    previous, monotonic, connected, terminal = "0" * 64, origin["origin_ns"], False, []
    for number, line in enumerate(raw.splitlines()):
        require(len(line) <= mcp.MAX_FRAME, "original MCP frame bound exceeded")
        envelope = runner.strict_json(line)
        require(type(envelope) is dict and set(envelope) == {"sequence", "previous_sha256", "event"}
                and type(envelope["sequence"]) is int and envelope["sequence"] == number
                and envelope["previous_sha256"] == previous and runner.encoded(envelope) == line,
                "original MCP journal chain changed")
        event = envelope["event"]
        require(type(event) is dict, "original MCP journal event is malformed")
        if number == 0:
            require(runner.encoded(event) == runner.encoded(expected_header),
                    "MCP journal changed parent, source, task clock or boot")
        else:
            endpoint = exact_int(event.get("monotonic_ns"), "original MCP event clock")
            require(endpoint >= monotonic, "original MCP event clock regressed")
            monotonic = endpoint
            kind = event.get("kind")
            if kind == "connected":
                require(not connected and type(event.get("tools")) is list,
                        "MCP connection did not follow its original close")
                actual = {row["name"]: row for row in event["tools"]}
                require(len(actual) == len(event["tools"]) and set(actual) == set(tools) | set(auxiliary),
                        "MCP connection inventory is incomplete")
                for name, expected in tools.items():
                    require(all(runner.encoded(actual[name].get(key)) == runner.encoded(expected[key])
                                for key in ("inputSchema", "outputSchema")),
                            "MCP business schema changed")
                require(all(actual[name] == row for name, row in auxiliary.items()),
                        "MCP auxiliary inventory changed")
                connected = True
            elif kind == "closed":
                require(connected and type(event.get("server_returncode")) is int
                        and runner.encoded(event.get("pending_original_request")) == runner.encoded(state.pending)
                        and event.get("remote_jobs_termination_inferred") is False,
                        "MCP process close or original pending identity is incomplete")
                connected = False
            else:
                require(connected, "MCP dispatch preceded a complete original connection")
            mcp.DurableMCP._apply(state, event)
            if kind == "terminal":
                terminal.append({"tool": event["request"]["tool"],
                    "arguments": deepcopy(event["request"]["arguments"]), "response": deepcopy(event["response"])})
                key = sha256(runner.encoded(terminal[-1])).hexdigest()
                require((root / "objects" / key).is_file() or cell["status"] == "failed",
                        "completed MCP response lost its recorded full object")
        previous = sha256(line).hexdigest()
    require(not connected and state.pending is None
            and type(cell.get("original_mcp_wire_calls")) is int
            and cell["original_mcp_wire_calls"] == state.wire_calls,
            "MCP process or original request remains unsettled")
    return {"present": True, "reference": reference, "wire_calls": state.wire_calls,
            "request_count": state.calls, "terminal_requests": terminal}


def _artifact(reference, objects):
    require(type(reference) is dict and type(reference.get("bytes")) is str
            and re.fullmatch(r"0|[1-9][0-9]*", reference["bytes"]),
            "original artifact reference has no exact decimal extent")
    raw = objects.raw(reference["sha256"])
    require(len(raw) == int(reference["bytes"]), "complete original artifact extent changed")
    return raw


def _build(key, objects, public):
    built = objects.document(key)
    require(type(built) is dict and built.get("variant_id") in VARIANTS,
            "original admitted variant build is missing")
    domain = {row["id"]: row for row in public["admissible_edit_domain"]["variants"]}
    core = _artifact(built["candidate"], objects)
    require(core == runner.encoded(domain[built["variant_id"]]["ast"])
            and sha256(core).hexdigest() == built["program_sha256"]
            == domain[built["variant_id"]]["ast_sha256"], "original build escaped its registered Core domain")
    emitted = built["emitted"]
    require(emitted.get("candidate") == built["candidate"]
            and emitted.get("codegen_backend") == "hia-direct"
            and emitted.get("llvm_codegen_used") is False and emitted.get("external_assembler_used") is False,
            "original build changed its actual direct backend")
    receipt_raw = _artifact(emitted["build_receipt"], objects)
    receipt = runner.strict_json(receipt_raw)
    require(sha256(receipt_raw).hexdigest() == built["build_receipt_sha256"]
            and receipt.get("core_sha256") == built["program_sha256"]
            and receipt.get("native_artifact") == emitted["native_artifact"],
            "original build receipt lost its source/final relationship")
    obj, final = _artifact(receipt["object_artifact"], objects), _artifact(emitted["native_artifact"], objects)
    require(sha256(obj).hexdigest() == built["object_sha256"] == receipt["object_sha256"]
            and sha256(final).hexdigest() == built["final_sha256"]
            and type(built["final_bytes"]) is int and len(final) == built["final_bytes"],
            "original Core/object/final bytes differ")
    for reference in built["verification_receipts"]:
        _artifact(reference, objects)
    if "evaluation" in built:
        result = built["evaluation"]["result"]
        for name in ("evaluation_receipt", "measurements", "full_cost_ledger"):
            _artifact(result[name], objects)
        require(result.get("termination_confirmed") is True and result.get("report_complete") is True,
                "admitted variant's actual public execution is not terminal")
    return {"build_sha256": key, "variant_id": built["variant_id"], "built": built,
            "program": runner.pin(core), "object": runner.pin(obj), "final": runner.pin(final),
            "independent_hidden_or_loaded_qualification_granted": False}


def _variant_receipts(cell, objects, public, selection_request):
    keys = list(objects.build_keys)
    for row in cell.get("proposals", []):
        require(type(row) is dict, "original proposal row is malformed")
        if "build_sha256" in row:
            keys.append(row["build_sha256"])
        else:
            require(row.get("status") == "rejected", "unsettled original proposal was hidden")
    if selection_request is not None:
        require(type(selection_request.get("pool")) is list, "original selection lost its actual pool")
        keys.extend(row["support_sha256"] for row in selection_request["pool"])
    rows = {key: _build(key, objects, public) for key in sorted(set(keys))}
    by_variant = {}
    for key, row in rows.items():
        previous = by_variant.get(row["variant_id"])
        require(previous is None or previous == row, "one registered variant acquired different original builds")
        by_variant[row["variant_id"]] = row
    if cell["status"] == "completed":
        selected = cell.get("selected_variant_id")
        require(selected in by_variant and cell.get("selected_artifact") == by_variant[selected]["final"],
                "completed decision did not use its exact recorded variant artifact")
    return {key: by_variant[key] for key in VARIANTS if key in by_variant}


def _ordinary_output_tree(root, readback):
    """Read the observer's SMT/native evidence subtree, never provider state."""
    rows = {}
    for name in readback.directory(root):
        path = root / name
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            for relative, reference in _ordinary_output_tree(path, readback).items():
                rows[name + "/" + relative] = reference
        else:
            unused, rows[name] = readback.observed(path, maximum=OBJECT_LIMIT)
    return rows


def _native_outputs(root, names, objects, origin, combined, cell, study_root, public):
    """Read actual bounded child owners; a failed call is never a passed use."""
    outcomes, selection_request = [], None
    for name in names:
        if name != "selection" and not re.fullmatch(r"loaded\.[1-9][0-9]*", name):
            continue
        directory = root / name
        members = objects.readback.directory(directory)
        request_path = directory / "request.json"
        request = None
        if "request.json" in members:
            raw, request_reference = objects.readback.observed(request_path, maximum=OBJECT_LIMIT, mode=0o400)
            request = runner.strict_json(raw)
            require(type(request) is dict and raw == runner.encoded(request) + b"\n"
                    and request.get("original_deadline_ns") == origin["deadline_ns"]
                    and request.get("original_boot_id") == origin["boot_id"]
                    and request.get("parent_binding_sha256") == sha256(runner.encoded(combined.binding)).hexdigest(),
                    "native child changed the original parent or monotonic interval")
            require(objects.raw(request["parent_binding_sha256"]) == runner.encoded(combined.binding),
                    "native request does not name the actual complete parent object")
            if name == "selection":
                require(request.get("schema") == "hepta.hia.maintenance-owned-selection.v3"
                        and request.get("arm") == cell["arm"]
                        and request.get("ndu_bridge") == combined.support.ndu_bridge
                        and request.get("objective_sha256") == sha256(runner.encoded(public["objective"])).hexdigest(),
                        "native selector changed its arm, support or original objective")
                selection_request = request
            else:
                require(request.get("schema") == "hepta.hia.maintenance-loaded-scalar.v3"
                        and request.get("export_abi") == public["export_abi"]
                        and request.get("cases") == public["public_workload"]["cases"]
                        and request.get("repetitions") == public["public_workload"]["repetitions"]
                            * public["objective"]["future_workload_batches"],
                        "native use changed the complete public ABI or workload")
                for field in ("program_sha256", "object_sha256", "final_sha256", "mcp_adoption_receipt_sha256"):
                    objects.raw(request[field])
        if "owner.json.request.json" not in members:
            require(cell["status"] == "failed" and set(members) <= {"request.json", "stdout", "stderr"},
                    "native process outcome is missing after possible launch")
            for stream in set(members) & {"stdout", "stderr"}:
                raw, unused = objects.readback.observed(directory / stream, maximum=0)
                require(raw == b"", "unlaunched native child has actual output")
            outcomes.append({"directory": name, "status": "input_preparation_refused_before_owner_request",
                             "request": request, "native_code_completion_claimed": False})
            continue
        require(request is not None and "owner.json" in members, "original native owner receipt is absent")
        owner_raw, owner_reference = objects.readback.observed(directory / "owner.json", maximum=4 << 20)
        owner = runner.strict_json(owner_raw)
        owner_request_raw, owner_request_reference = objects.readback.observed(directory / "owner.json.request.json", maximum=262144)
        owner_request = runner.strict_json(owner_request_raw)
        cleanup = owner.get("cleanup", {})
        seconds = owner_request.get("qualification_seconds")
        require(type(owner) is dict and type(owner_request) is dict
                and owner.get("schema") == owner_request.get("schema") == "hepta.hia.selfhost-process-owner.v1"
                and owner.get("implementation_sha256") == owner_request.get("implementation_sha256") == runner.OWNER_SHA256
                and owner.get("request_sha256") == sha256(owner_request_raw).hexdigest()
                and type(seconds) in {int, float} and math.isfinite(seconds) and 0 < seconds <= 10
                and type(owner_request.get("cleanup_seconds")) is int and owner_request["cleanup_seconds"] == 3
                and owner.get("qualification_seconds") == seconds and owner.get("cleanup_seconds") == 3
                and type(owner_request.get("started_ns")) is type(owner_request.get("deadline_ns")) is int
                and owner_request["deadline_ns"] - owner_request["started_ns"] == int(seconds * 1e9)
                and owner_request["started_ns"] >= origin["origin_ns"]
                and type(owner.get("returncode")) is int
                and owner.get("status") in {"OWNED_PROCESS_COMPLETED", "QUALIFICATION_FAILED", "QUALIFICATION_TIMEOUT"}
                and owner.get("subreaper_enabled") is True and owner.get("event_overflow") is False
                and cleanup.get("complete") is True and cleanup.get("observed_echild") is True
                and cleanup.get("leader_reaped") is True and cleanup.get("deadline_exceeded") is False
                and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
                and 0 <= exact_int(cleanup.get("elapsed_ns"), "native cleanup") <= 3_000_000_000,
                "original native outcome, budget or complete descendant cleanup is unsettled")
        require(owner_request.get("stdout_path") == str(directory / "stdout")
                and owner_request.get("stderr_path") == str(directory / "stderr")
                and owner_request.get("receipt_path") == str(directory / "owner.json"),
                "native owner redirected its original outputs")
        entry = ("import runpy,sys;source=sys.argv.pop(1);package=sys.argv.pop(1);"
                 "module=sys.argv.pop(1);sys.path.insert(0,source);sys.path.insert(0,package);"
                 "runpy.run_module(module,run_name='__main__')")
        module = "tools.hia_maintenance_selection" if name == "selection" else "tools.hia_maintenance_loaded"
        command = [sys.executable, "-I", "-B", "-c", entry, str(study_root),
                   str(combined.support.package_root), module, "--request", str(request_path),
                   "--output", str(directory / "observation")]
        if name != "selection":
            for option, field in (("program", "program_sha256"), ("object", "object_sha256"), ("final", "final_sha256")):
                command.extend(("--" + option, str(root / "objects" / request[field])))
        require(owner_request.get("command") == command and owner_request.get("cwd") == str(study_root)
                and owner_request.get("env") == runner.ENVIRONMENT,
                "native owner did not execute the same frozen study and support bytes")
        retained = objects.owner_objects.get(owner["request_sha256"], [])
        require(len(retained) == 1, "original native owner lost its complete retained result")
        object_key, observed_owner = retained[0]
        require({key: value for key, value in observed_owner.items()
                 if key not in {"receipt_sha256", "supervisor_returncode"}} == owner
                and observed_owner.get("receipt_sha256") == sha256(owner_raw).hexdigest()
                and type(observed_owner.get("supervisor_returncode")) is int
                and observed_owner["supervisor_returncode"] in (0, 1),
                "retained native owner differs from its physical terminal receipt")
        original_streams = {}
        for stream in ("stdout", "stderr", "owner.json.stdout.log", "owner.json.stderr.log"):
            raw, reference = objects.readback.observed(directory / stream, maximum=runner.LIMIT)
            original_streams[stream] = reference
        observation = None
        if "observation" in members:
            observed_names = _ordinary_output_tree(directory / "observation", objects.readback)
            if "RESULT.json" in observed_names:
                raw, reference = objects.readback.observed(directory / "observation/RESULT.json", maximum=OBJECT_LIMIT)
                try:
                    document = runner.strict_json(raw)
                except (ValueError, UnicodeError, RecursionError) as error:
                    document = {"unparsed_original_output": type(error).__name__}
                observation = {"reference": reference, "document": document, "physical_files": observed_names}
        outcomes.append({"directory": name, "request": request, "owner": owner,
            "owner_reference": owner_reference, "owner_request": owner_request,
            "owner_request_reference": owner_request_reference, "retained_owner_object": object_key,
            "streams": original_streams, "observation": observation,
            "native_code_completion_claimed": owner["status"] == "OWNED_PROCESS_COMPLETED"})
    if cell["status"] == "completed":
        require({row["directory"] for row in outcomes} == {"selection", "loaded.1", "loaded.2", "loaded.3"}
                and all(row.get("owner", {}).get("status") == "OWNED_PROCESS_COMPLETED"
                        and row["owner"].get("returncode") == 0 for row in outcomes),
                "completed cell lacks all actual selection/use/restart/rollback child closures")
    return outcomes, selection_request


def _provider_turns(row, plan, cell, events, objects, origin, owner_end_ns):
    objects.readback.verify_file(plan["provider"]["binary"])
    turns = cell.get("provider_turns")
    require(type(turns) is list and len(turns) <= 3, "original provider attempt count changed")
    model_events = [event for event in events if event["phase"] == "model"]
    require(len(turns) == len(model_events), "original model intent lost its actual provider outcome")
    if row["phase"] == "heldout":
        calibration, calibration_binding = runner.calibrations(
            row["calibration"], row["arm"], plan, provider, objects.readback)
    else:
        require(row["calibration"] == [], "calibration cell received another task's feedback")
        calibration, calibration_binding = [], []
    public_raw = objects.readback.read(row["public"])
    public = runner.canonical(public_raw, row["public"]["sha256"], "original public task")
    grammar = objects.readback.read(plan["grammar"]).decode("utf-8", "strict")
    charged, results = 0, []
    for number, (turn, event) in enumerate(zip(turns, model_events), 1):
        charge = runner.calibration_turn(objects.root, turn, number, public, grammar,
            plan, provider, objects.readback,
            settled_failure=cell["status"] == "failed" and number == len(turns),
            expected_calibration=calibration)
        actual = turn["receipt"]
        request = objects.document(actual["request_sha256"])
        costs = request["original_budget_and_observed_costs"]
        require(type(costs) is dict and costs.get("original") == {"wall_ns": 180_000_000_000, "model_tokens": 32768}
                and all(type(value) is int for value in costs["original"].values())
                and type(costs.get("observed_known_model_tokens")) is int
                and costs["observed_known_model_tokens"] == charged
                and costs.get("model_usage_complete") is True
                and type(costs.get("remaining_tokens")) is int
                and costs["remaining_tokens"] == max(0, 32768 - charged) == actual["remaining_tokens"],
                "provider prompt reset or concealed original model usage")
        prompt_wall = exact_int(costs.get("observed_wall_ns"), "provider prompt wall")
        prompt_left = exact_int(costs.get("remaining_wall_ns"), "provider prompt remainder", minimum=1)
        delivery = exact_int(turn.get("timing_host_observed_end_ns"), "provider delivery endpoint")
        sampled = origin["deadline_ns"] - actual["remaining_wall_ns"] - origin["origin_ns"]
        require(prompt_wall + prompt_left == 180_000_000_000
                and event["start_offset_ns"] <= prompt_wall <= sampled <= event["operation_start_offset_ns"]
                and origin["origin_ns"] + event["end_offset_ns"] <= delivery <= owner_end_ns,
                "provider used a renewed allowance or another timing clock")
        require(event.get("output") == actual and event.get("model_tokens") == charge
                and event.get("error") is None and event.get("status") in {"completed", "rejected", "failed"},
                "original provider outcome differs from the complete phase receipt")
        charged += charge
        results.append({"index": number, "receipt_sha256": turn["receipt_sha256"],
                        "request_sha256": actual["request_sha256"], "charged_model_tokens": charge,
                        "timing_host_observed_end_ns": delivery, "receipt": deepcopy(actual)})
    require(charged == cell["costs"]["known_model_tokens"], "full original provider usage differs from its cell")
    return results, calibration_binding


ORIGINAL_FILES = ("owner.json", "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
                  "child.stdout", "child.stderr", "CHILD-ADMISSION.jsonl", "CHILD-RESULT.json",
                  "cell/CELL-RESULT.json", "cell/CELL-ORIGIN.json")


def _arm(row, plan, study, combined, public, readback):
    output = Path(plan["output_root"]) / row["id"]
    readback.directory(output)
    result, result_reference = _raw_result(output / "RUNNER-RESULT.json", readback)
    require(type(result) is dict and result.get("schema") == runner.SCHEMA
            and result.get("status") in {"completed", "failed"}
            and result.get("cell_id") == row["id"] and result.get("phase") == row["phase"]
            and result.get("arm") == row["arm"] and result.get("study") == plan["study"]
            and result.get("provider") == plan["provider"] and result.get("public_task") == row["public"]
            and result.get("parent_binding_sha256") == plan["parent"]["binding_sha256"]
            and result.get("support_binding_sha256") == plan["support"]["binding_sha256"]
            and result.get("plan", {}).get("sha256") == sha256(runner.encoded(plan)).hexdigest()
            and result.get("launch_error") is None,
            "one of the four original submissions is missing, unknown or from another frozen study")
    launch, launch_reference = _raw_result(output / "LAUNCH.json", readback)
    require(launch.get("cell_id") == row["id"] and launch.get("arm") == row["arm"]
            and launch.get("phase") == row["phase"] and launch.get("public_task") == row["public"]
            and launch.get("study") == plan["study"] and launch.get("provider") == plan["provider"]
            and launch.get("output") == str(output) and launch.get("boot_id") == runner.boot_id()
            and launch.get("plan") == result["plan"]
            and launch_reference["sha256"] == result.get("launch_sha256"),
            "original permanent intent changed task, host, phase or source")
    originals, raw = {}, {}
    for name in ORIGINAL_FILES:
        raw[name], reference = readback.observed(output / name, maximum=runner.LIMIT)
        original = {"path": reference["path"], "present": True,
                    **{key: reference[key] for key in ("bytes", "sha256", "mode")},
                    "physical": readback.rows[reference["path"]]["physical"]}
        require(result.get("originals", {}).get(name) == original,
                "original owner/child/phase output differs from its permanent runner readback")
        originals[name] = original
    for field, name in (("owner_receipt", "owner.json"), ("owner_request", "owner.json.request.json"),
                        ("child_result", "CHILD-RESULT.json"), ("cell_result", "cell/CELL-RESULT.json"),
                        ("cell_origin", "cell/CELL-ORIGIN.json")):
        require(result.get(field) == runner.evidence_reference(originals[name]),
                "original runner summary lost its exact physical reference")
    documents = {name: runner.strict_json(raw[name]) for name in
                 ("owner.json", "CHILD-RESULT.json", "cell/CELL-RESULT.json")}
    packet = {"plan": launch["plan"]["path"], "plan_sha256": launch["plan"]["sha256"],
              "cell_id": row["id"], "output": str(output), "launch_sha256": launch_reference["sha256"]}
    runner_raw, unused = runner.source_bytes(study.root, runner.SELF, study.files[runner.SELF])
    command = [sys.executable, "-I", "-B", "-c",
               runner.bootstrap(runner_raw, packet, study.root / runner.SELF)]
    runner.original_links(launch, command, originals, raw, documents)
    owner, child, cell = (documents[name] for name in
                          ("owner.json", "CHILD-RESULT.json", "cell/CELL-RESULT.json"))
    require(runner.classify(owner, raw["owner.json.request.json"], child, cell) == result["status"]
            and cell.get("native_outcomes_complete") is True
            and cell.get("original_pending_mcp_request") is None,
            "original process, native effects, provider usage or pending request is not terminal")
    original_return = result.get("original_owner_return")
    require(type(original_return) is dict
            and {key: value for key, value in original_return.items()
                 if key not in {"receipt_sha256", "supervisor_returncode"}} == owner
            and original_return.get("receipt_sha256") == sha256(raw["owner.json"]).hexdigest()
            and type(original_return.get("supervisor_returncode")) is int
            and original_return["supervisor_returncode"] in (0, 1),
            "original complete owner return differs from its retained physical receipt")
    origin = runner.strict_json(raw["cell/CELL-ORIGIN.json"])
    root = output / "cell"
    names = readback.directory(root)
    objects = Objects(root, readback)
    require(objects.raw(row["public"]["sha256"]) == runner.encoded(public),
            "original cell did not retain its complete registered public task")
    events = _phase_ledger(cell, objects, origin)
    owner_end = exact_int(owner["cleanup"].get("started_ns"), "original owner cleanup start") + owner["cleanup"]["elapsed_ns"]
    require(owner_end >= origin["origin_ns"] + cell["costs"]["measured_wall_ns"],
            "original child costs extend beyond the actual owner lifetime")
    providers, calibration_binding = _provider_turns(row, plan, cell, events, objects, origin, owner_end)
    protocol = _mcp_journal(root, cell, origin, combined, readback)
    native, selection_request = _native_outputs(root, names, objects, origin, combined, cell, study.root, public)
    variants = _variant_receipts(cell, objects, public, selection_request)
    native_work = cell.get("native_work_ns")
    require((type(native_work) is int and native_work >= 0)
            or (native_work is None and cell["status"] == "failed" and not native and protocol["wire_calls"] == 0),
            "original native cost is unknown after possible execution")
    require(cell["status"] == "failed" or native_work <= 10_000_000_000,
            "completed cell exceeded its original cumulative native allowance")
    outer = exact_int(result.get("outer_observed_wall_ns"), "complete original runner wall")
    pre_owner = exact_int(result.get("pre_owner_admission_wall_ns"), "original bootstrap wall")
    owner_wall = owner_end - origin["origin_ns"]
    require(pre_owner + owner_wall <= outer and result.get("known_model_tokens") == cell["costs"]["known_model_tokens"]
            and result.get("model_usage_complete") is True,
            "original complete wall cost or provider ledger was shortened")
    costs = {"complete_original_runner_wall_ns": outer, "pre_owner_wall_ns": pre_owner,
        "original_owner_wall_ns": owner_wall, "cell_contiguous_wall_ns": cell["costs"]["measured_wall_ns"],
        "known_model_tokens": cell["costs"]["known_model_tokens"], "model_usage_complete": True,
        "native_work_ns": cell.get("native_work_ns"), "native_outcomes_complete": True,
        "nested_wall_costs_are_not_added": True, "calibration_binding": calibration_binding,
        "billed_cost": None}
    return {"cell_id": row["id"], "arm": row["arm"], "phase": row["phase"], "status": result["status"],
        "runner_reference": result_reference, "launch_reference": launch_reference,
        "result": result, "owner": owner, "child": child, "cell": cell, "origin": origin,
        "phase_receipts": events, "provider_receipts": providers, "mcp": protocol,
        "native_receipts": native, "variant_receipts": variants, "costs": costs,
        "complete_objects": deepcopy(objects.inventory), "independent_task_label": "UNSETTLED"}


def _public_rows(plan, task_id, readback):
    require(type(task_id) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", task_id),
            "explicit original public task id required")
    documents, identities = {}, {}
    for row in plan["cells"]:
        key = row["public"]["sha256"]
        if key in documents:
            continue
        raw = readback.read(row["public"])
        document = runner.canonical(raw, key, "frozen complete public task")
        require(type(document) is dict and set(document) == set(provider.PUBLIC_FIELDS)
                and type(document.get("id")) is str and document["id"] not in identities,
                "a public task id was omitted, repeated or rebound")
        domain = document.get("admissible_edit_domain", {})
        require(type(domain) is dict and domain.get("schema") == "hepta.hia.maintenance-finite-core-domain.v3"
                and type(domain.get("variants")) is list and len(domain["variants"]) == 4
                and [variant.get("id") for variant in domain["variants"]] == list(VARIANTS),
                "complete original public finite domain differs")
        for variant in domain["variants"]:
            require(type(variant) is dict and set(variant) == {"id", "ast", "ast_sha256"}
                    and type(variant["ast"]) is dict
                    and sha256(runner.encoded(variant["ast"])).hexdigest() == variant["ast_sha256"],
                    "complete original Core AST identity differs")
        documents[key] = document
        identities[document["id"]] = key
    require(task_id in identities, "task is not in the original forty-cell plan")
    selected = identities[task_id]
    rows = [row for row in plan["cells"] if row["public"]["sha256"] == selected]
    require(len(rows) == 4 and {row["arm"] for row in rows} == set(runner.ARMS)
            and len({row["phase"] for row in rows}) == 1,
            "all four same-task/phase original arms are required")
    return documents[selected], {row["arm"]: row for row in rows}


class ClosedSubmissionSet:
    """A readback capability created only after every original arm closes."""

    def __init__(self, token, *, public, phase, arms, binding, readback, recheck):
        require(token is _CLOSED, "use the real four-submission physical reader")
        self._public, self._phase, self._arms = deepcopy(public), phase, deepcopy(arms)
        self._binding = deepcopy(binding)
        self._readback, self._recheck, self._broken = readback, recheck, False
        self._variants = {identifier: [] for identifier in VARIANTS}
        for arm in runner.ARMS:
            current = self._arms[arm]
            for identifier, value in current["variant_receipts"].items():
                built = value["built"]
                references = {name: current["complete_objects"][built[key]]
                    for name, key in (("program", "program_sha256"), ("object", "object_sha256"), ("final", "final_sha256"))}
                self._variants[identifier].append({"arm": arm, "cell_id": current["cell_id"],
                    **deepcopy(value), "physical_references": references})

    @property
    def public(self):
        return deepcopy(self._public)

    @property
    def phase(self):
        return self._phase

    @property
    def arms(self):
        return deepcopy(self._arms)

    @property
    def costs(self):
        return {arm: deepcopy(self._arms[arm]["costs"]) for arm in runner.ARMS}

    @property
    def variant_receipts(self):
        return deepcopy(self._variants)

    @property
    def binding(self):
        return deepcopy(self._binding)

    def check_files(self):
        require(not self._broken, "the original submission capability is already unsettled")
        try:
            self._recheck()
            self._readback.terminal()
            require(self._binding["physical_readback"] == self._readback.binding(),
                    "original complete submission binding changed")
            return self.binding
        except Exception as error:
            self._broken = True
            if isinstance(error, UnsettledSubmissions):
                raise
            raise UnsettledSubmissions("original complete submission readback failed: " + str(error)) from error

    def closed_variant(self, identifier):
        """Return actual captured bytes, or None for an unevaluated member.

        An ambiguous cross-arm image is explicitly unsettled; this method never
        selects a favorable copy, compiles a substitute or grants load/ABI proof.
        """
        require(identifier in VARIANTS, "unknown registered domain member")
        require(not self._broken, "the original submission capability is already unsettled")
        self._readback.before()
        rows = self._variants[identifier]
        if not rows:
            return None
        actual = None
        origins = []
        try:
            for row in rows:
                pieces = {name: self._readback.read(reference)
                          for name, reference in row["physical_references"].items()}
                require(actual is None or pieces == actual,
                        "same Core variant has different original cross-arm object/final bytes")
                actual = pieces
                origins.append({"arm": row["arm"], "cell_id": row["cell_id"],
                    "build_sha256": row["build_sha256"], "physical_references": deepcopy(row["physical_references"])})
            self._readback.before()
        except Exception as error:
            self._broken = True
            if isinstance(error, UnsettledSubmissions):
                raise
            raise UnsettledSubmissions("complete original variant bytes unavailable: " + str(error)) from error
        return {"variant_id": identifier, **actual, "origins": origins,
                "independent_hidden_or_loaded_qualification_granted": False}


def read_submissions(plan_path, expected_plan_sha256, task_id, *, admission, support, deadline_ns):
    """Read the complete four-arm closure using an existing audit interval.

    admission and support must be real reader objects from this same frozen
    study. They are rechecked before and after the full submission readback.
    The API never accepts private inputs; callers must obtain this object and
    recheck it before loading their separately held private audit documents.
    """
    try:
        require(type(admission) is ParentAdmission and type(support) is SupportedPackage,
                "actual ParentAdmission and SupportedPackage readers are required")
        readback = Readback(deadline_ns)
        require(admission._deadline_ns == deadline_ns and type(admission._deadline_ns) is int,
                "parent admission must share the original absolute audit deadline")
        path = runner.physical_path(str(plan_path), "frozen plan")
        plan_raw, plan_reference = readback.observed(path, maximum=runner.LIMIT)
        require(plan_reference["sha256"] == digest(expected_plan_sha256, "frozen plan digest"),
                "complete frozen plan bytes differ")
        plan = runner.validate_plan(plan_raw, expected_plan_sha256)
        study = runner.Study(plan["study"])
        readback.before()
        for module, name in ((sys.modules[__name__], SELF), (runner, runner.SELF),
                             (provider, "tools/hia_maintenance_provider.py"),
                             (judge, "tools/hia_maintenance_judge.py"),
                             (mcp, "tools/hia_maintenance_mcp.py"),
                             (parent_reader, "tools/hia_maintenance_parent.py"),
                             (support_reader, "tools/hia_maintenance_support.py")):
            require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                    "submission reader was not loaded from the frozen complete study")
            runner.source_bytes(study.root, name, study.files[name])
        runner.protocol_admission(study, plan, parent_reader)
        request = admission._request
        require(all(request.get(key) == plan["parent"][key] for key in
                    ("runtime_source", "hepta_source", "campaign", "outer_sha256")),
                "actual qualified parent reader points to another source or installation")
        parent_binding = admission.check_parent()
        require(sha256(runner.encoded(parent_binding)).hexdigest() == plan["parent"]["binding_sha256"],
                "actual complete parent differs from this frozen plan")
        support_binding = support.check_files()
        support_raw = readback.read(plan["support"]["manifest"])
        require(runner.encoded(support_binding) == support_raw
                and sha256(support_raw).hexdigest() == plan["support"]["binding_sha256"]
                and support.package_root == Path(plan["support"]["output"]) / "package"
                and support_binding.get("parent_binding_sha256") == plan["parent"]["binding_sha256"],
                "actual observer support is not from this same qualified parent")
        combined = runner.CombinedAdmission(admission, support, plan["study"])
        public, rows = _public_rows(plan, task_id, readback)
        readback.verify_file(plan["provider"]["binary"])
        # Public input is read internally to identify the fixed task. Nothing
        # is returned to a private audit until all four original arms close.
        arms = {arm: _arm(rows[arm], plan, study, combined, public, readback) for arm in runner.ARMS}
        require(all(arms[arm]["result"]["plan"] == plan_reference for arm in runner.ARMS),
                "four submissions do not bind this actual original plan file")

        def recheck():
            readback.before()
            require(admission._deadline_ns == deadline_ns, "audit deadline was replaced")
            study.check()
            require(runner.encoded(admission.check_parent()) == runner.encoded(parent_binding)
                    and runner.encoded(support.check_files()) == runner.encoded(support_binding),
                    "qualified parent or complete observer support changed")
            readback.before()

        recheck()
        readback.terminal()
        binding = {"schema": SCHEMA, "plan": plan_reference, "task_id": task_id,
            "audit_commitment_sha256": plan["audit_commitment_sha256"],
            "public_task": rows[runner.ARMS[0]]["public"], "phase": rows[runner.ARMS[0]]["phase"],
            "study": deepcopy(plan["study"]), "parent_binding_sha256": plan["parent"]["binding_sha256"],
            "support_binding_sha256": plan["support"]["binding_sha256"], "provider": deepcopy(plan["provider"]),
            "timing_boot_id": runner.boot_id(), "audit_deadline_ns": deadline_ns,
            "arms": {arm: {"cell_id": arms[arm]["cell_id"], "status": arms[arm]["status"],
                            "runner_reference": arms[arm]["runner_reference"]} for arm in runner.ARMS},
            "physical_readback": readback.binding(), "all_four_original_submissions_closed": True,
            "private_inputs_read_by_this_reader": False, "independent_task_label": "UNSETTLED",
            "actual_study_decision_or_benefit_qualified": False}
        return ClosedSubmissionSet(_CLOSED, public=public, phase=binding["phase"], arms=arms,
                                   binding=binding, readback=readback, recheck=recheck)
    except Exception as error:
        if isinstance(error, UnsettledSubmissions):
            raise
        raise UnsettledSubmissions("original four-arm closure could not be confirmed: " + str(error)) from error
