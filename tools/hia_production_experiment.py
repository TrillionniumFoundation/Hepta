"""Costed production calibration through one actual installed MCP parent.

Only stdlib is imported before the unchanged R7 parent reader has admitted the
common installation. New experiment code has a separate complete source
freeze. Both policies see the same public task and original allowances. This
known production calibration cannot qualify an unseen maintenance cohort.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import time
import types

SCHEMA = "hepta.hia.agent.production-experiment.v1"
PROTOCOL_SCHEMA = "hepta.hia.agent.production-experiment-protocol.v1"
PROVIDER_WORKER_SCHEMA = "hepta.hia.agent.production-provider-worker.v1"
ROLES = frozenset({"runner", "provider", "task", "policy", "policy_worker", "mcp", "observer", "goal"})
ARMS = ("ordinary", "ndu")
BUDGET = {"wall_ns": 180_000_000_000, "model_tokens": 32768}
OBJECTIVE = {"schema": "hepta.hia.agent.objective.v1", "metric": "latency_ns",
    "required_claims": ["core_admission", "behavior_equivalence", "encoding_check", "lowering_refinement"],
    "allow_unchanged": False, "min_improvement_ratio": 0.0, "require_net_benefit": True}
ERROR_CODES = frozenset({"provider_content_rejected", "provider_incomplete", "candidate_import_rejected",
    "candidate_structure_changed", "candidate_goal_unproved", "candidate_equivalence_unproved",
    "candidate_encoding_unproved", "candidate_measurement_incomplete", "original_allowance_exhausted"})
MAX_FILE = 8 << 20


class ExperimentBlocked(RuntimeError):
    """Infrastructure or original ownership cannot become a rejected proposal."""


class CandidateRejected(ValueError):
    def __init__(self, code):
        require(code in ERROR_CODES, "registered candidate rejection code required")
        self.code = code
        super().__init__(code)


def require(value, message):
    if not value:
        raise ValueError("production experiment: " + message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def decode(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def read(path, maximum=MAX_FILE):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "absolute ordinary input parent required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.geteuid()
                and before.st_size <= maximum, "bounded owned single-link input required")
        chunks, size = [], 0
        while chunk := os.read(fd, min(65536, maximum + 1 - size)):
            chunks.append(chunk)
            size += len(chunk)
            require(size <= maximum, "input grew past bound")
        after = os.fstat(fd)
        named = path.lstat()
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
        require(all(getattr(before, key) == getattr(after, key) == getattr(named, key) for key in fields),
                "input changed during read")
        return b"".join(chunks)
    finally:
        os.close(fd)


def new_file(path, value, *, raw=False):
    content = value if raw else wire(value) + b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(content)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)


def source_files(roles):
    require(type(roles) is dict and set(roles) == ROLES, "complete eight-role experiment source freeze required")
    result = {}
    for name, path in sorted(roles.items()):
        path = Path(path).absolute()
        raw = read(path)
        require(path.suffix == ".py", "only explicit Python experiment roles admitted")
        compile(raw, str(path), "exec", dont_inherit=True)
        result[name] = {"path": str(path), **pin(raw)}
    require(len({row["path"] for row in result.values()}) == len(ROLES), "distinct complete source roles required")
    require(result["runner"]["path"] == str(Path(__file__).absolute()), "frozen runner must be this complete file")
    return result


def protocol_document(sources):
    return {"schema": PROTOCOL_SCHEMA, "sources": sources, "arms": list(ARMS),
        "budget": BUDGET, "max_provider_turns": 3, "max_mcp_calls": 192,
        "objective": OBJECTIVE, "first_proposal": "one common mandatory calibration proposal after baseline admission",
        "following_proposals": "only a disclosed feasible continuation selected by the actual arm",
        "forecasts": "previous complete observed pipeline cost; unknown forecast stays unavailable",
        "future_use": "one already registered complete workload, with no invented deployment horizon",
        "original_baseline_eligible": True, "automatic_model_or_process_retry": False,
        "failed_and_unknown_costs_retained": True, "unknown_cost_is_zero": False,
        "raw_evidence_scope": "original 8 MiB CAS object and 256 MiB aggregate limits; larger goal originals remain on disk and block this calibration",
        "purpose": "calibration", "heldout_eligible": False,
        "source_closure": "eight separately frozen experiment roles plus the complete admitted R7/D411 trees",
        "shared_preparation_cost": "measured once at campaign level and shown equally as an analytical half-share; never hidden in a per-cell total",
        "cell_endpoint": "Journal close includes native and model process cleanup; a late cleanup cannot turn an over-budget cell into a pass",
        "adoption": "requires original strict net-benefit tool gate; advice never overrides it",
        "economic_advantage_claimed": False}


def freeze_protocol(roles, output):
    document = protocol_document(source_files(roles))
    new_file(Path(output).absolute(), document)
    return document


def load_protocol(path):
    raw = read(Path(path).absolute())
    document = decode(raw)
    require(type(document) is dict and document.get("schema") == PROTOCOL_SCHEMA, "frozen protocol schema")
    # Rebuild all protocol semantics without creating another registration.
    sources = source_files({name: row["path"] for name, row in document["sources"].items()})
    require(document.get("sources") == sources,
            "complete frozen experiment source changed")
    require(raw == wire(protocol_document(sources)) + b"\n",
            "original production protocol differs")
    return document, pin(raw)


def load_role(protocol, name):
    row = protocol["sources"][name]
    raw = read(Path(row["path"]))
    require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")}, "complete source role changed: " + name)
    module = types.ModuleType("hia_frozen_production_" + name)
    module.__file__ = row["path"]
    sys.modules[module.__name__] = module
    exec(compile(raw, row["path"], "exec", dont_inherit=True), module.__dict__)
    return module


def observed_costs(journal, totals, *, now_ns=None):
    """Only the actual contiguous Journal can supply a new request allowance."""
    now = time.monotonic_ns() if now_ns is None else now_ns
    summary = totals(journal.entries)
    require(journal.origin <= journal.cursor <= now and
            summary["observed_wall_ns"] == journal.cursor-journal.origin,
            "actual disjoint Journal wall intervals do not reconcile")
    elapsed = now-journal.origin
    tokens = summary["observed_model_tokens"] if summary["complete"] else None
    return {"original_wall_ns": BUDGET["wall_ns"], "original_model_tokens": BUDGET["model_tokens"],
        "observed_wall_ns": elapsed, "remaining_wall_ns": BUDGET["wall_ns"]-elapsed,
        "observed_model_tokens": tokens,
        "remaining_model_tokens": None if tokens is None else BUDGET["model_tokens"]-tokens,
        "costs_complete": summary["complete"]}


def proof_status(result, wanted):
    require(type(result) is dict and type(result.get("checks")) is list, "actual verification checks required")
    rows = result["checks"]
    require([row.get("claim") for row in rows] == list(wanted), "actual proof claim inventory differs")
    statuses = [row.get("status") for row in rows]
    require(all(value in ("proved", "refuted", "unknown", "unsupported", "not_run") for value in statuses),
            "registered proof dispositions required")
    return "proved" if all(value == "proved" for value in statuses) else "refuted" if "refuted" in statuses else "unknown"


def admitted_candidate(response):
    """Only explicit original syntax/Core diagnostics are candidate failures."""
    if response["status"] == "completed":
        return response["result"]["candidate"]
    error = response.get("error", {})
    syntax = error.get("phase") == "syntax" and error.get("code") in {
        "E_HIA_ASSEMBLY", "E_HIA_ASSEMBLY_LIMIT"}
    core = error.get("phase") == "core_verification" and error.get("code") in {
        "E_HIA_CALL", "E_HIA_CFG", "E_HIA_EFFECT", "E_HIA_FORMAT", "E_HIA_LIMIT",
        "E_HIA_LOAN", "E_HIA_NAME", "E_HIA_OPCODE", "E_HIA_PROGRAM", "E_HIA_RESOURCE",
        "E_HIA_SCHEMA", "E_HIA_SSA", "E_HIA_TYPE"}
    if response["status"] == "rejected" and error.get("retry_action") == "correct_input" and (syntax or core):
        raise CandidateRejected("candidate_import_rejected")
    raise ExperimentBlocked("candidate import returned an unsettled or infrastructure diagnostic")


def same_structure(baseline, candidate):
    """Only pure scalar operations may change in this registered production leaf."""
    def structure(value):
        result = deepcopy(value)
        require(type(result) is dict and type(result.get("functions")) is list, "complete Core program required")
        for function in result["functions"]:
            require(type(function.get("blocks")) is list, "complete function blocks required")
            for block in function["blocks"]:
                require(type(block.get("ops")) is list, "complete scalar operation list required")
                block["ops"] = []
        return result
    return structure(baseline) == structure(candidate)


def public_feedback(round_index, disposition, costs, *, candidate=None, core="not_attempted",
                    goal="not_attempted", equivalence="not_attempted", encoding="not_attempted",
                    measurement=None, error=None):
    require(error is None or error in ERROR_CODES, "fixed public machine error code required")
    result = {"round": round_index, "disposition": disposition, "candidate_sha256": candidate,
        "core_admission": core, "goal_status": goal, "equivalence_status": equivalence,
        "encoding_status": encoding, "actual_costs": deepcopy(costs), "evaluation": None,
        "error": None if error is None else {"phase": "production_calibration", "code": error}}
    if measurement is not None:
        require(type(measurement) is dict and measurement.get("metric") == "latency_ns", "original latency measurement required")
        before, after = measurement.get("baseline_value"), measurement.get("candidate_value")
        require(all(type(value) is str and value.isascii() and value.isdigit() for value in (before, after)),
                "original exact integer latency fields required")
        result["evaluation"] = {"metric": "latency_ns", "baseline_value": int(before),
            "candidate_value": int(after), "sample_count": measurement["planned_cases"],
            "all_cases_correct": measurement.get("outcome") not in ("incorrect", "inconclusive", "budget_exceeded"),
            "planned_workload_complete": measurement["planned_workload_complete"],
            "observed_improvement": measurement.get("outcome") == "improved", "uncertainty_ns": None}
    return result


def import_objects(evidence, output, inventory, expected_bytes=None):
    require(type(inventory) is dict and len(inventory) <= 16384, "complete bounded child CAS inventory required")
    objects = Path(output) / "objects"
    require(objects.is_dir() and not objects.is_symlink()
            and {path.name for path in objects.iterdir()} == set(inventory), "child CAS object domain changed")
    total = 0
    for identity, row in inventory.items():
        require(type(identity) is str and len(identity) == 64 and all(c in "0123456789abcdef" for c in identity)
                and set(row) == {"sha256", "byte_size"}
                and row["sha256"] == identity, "closed original child CAS record required")
        raw = read(objects / identity)
        require(len(raw) == row["byte_size"] and sha256(raw).hexdigest() == identity
                and evidence.put(raw, binary=True) == identity, "original child CAS bytes changed")
        total += len(raw)
    require(expected_bytes is None or type(expected_bytes) is int and expected_bytes == total,
            "whole original child CAS byte total differs")
    return total


def retain_goal_originals(evidence, output, result):
    """Retain the actual worker streams and loaded bytes, including failed ones."""
    names = ("descriptor.json", "assessor.stdin", "assessor.stdout", "assessor.stderr",
        "assessor.command.json", "cnf.loaded.before.bin", "cnf.loaded.before.maps",
        "cnf.loaded.after.bin", "cnf.loaded.after.maps", "RESULT.json")
    retained, raw = {}, {}
    for name in names:
        path = Path(output) / name
        if path.exists():
            raw[name] = read(path, 64 << 20)
            require(len(raw[name]) <= MAX_FILE, "goal original exceeds the unchanged 8 MiB calibration CAS limit")
            retained[name] = {**pin(raw[name]), "object_sha256": evidence.put(raw[name], binary=True)}
    require("RESULT.json" in raw and decode(raw["RESULT.json"]) == result,
            "complete original goal result differs from its retained receipt")
    process = result.get("process", {})
    if process.get("successful_execution") is True and result.get("complete_input_custody_unchanged") is True:
        require(set(raw) == set(names), "complete settled native goal originals required")
        native = result["native"]
        require(decode(raw["assessor.stdout"]) == native
                and decode(raw["assessor.command.json"]) == process["command"]
                and pin(raw["assessor.stdin"]) == native["input"], "actual goal streams or owner receipt differ")
        for label in ("before", "after"):
            require(pin(raw["cnf.loaded."+label+".bin"]) == native["loaded_"+label]["image"]
                    and pin(raw["cnf.loaded."+label+".maps"]) == native["loaded_"+label]["maps"],
                    "complete original loaded native bytes or maps differ")
    return retained


class OwnedGoal:
    def __init__(self, binding, evidence):
        self.binding, self.evidence = binding, evidence
        self.blocked = False
        self.attempts = []

    def assess(self, program, absolute_deadline_ns, *, output):
        if self.blocked:
            raise ExperimentBlocked("previous original native goal authority remains unsettled")
        self.blocked = True
        attempt = {"output": str(output), "started_ns": time.monotonic_ns()}
        self.attempts.append(attempt)
        try:
            result = self.binding.assess(program, absolute_deadline_ns, output=output)
            result_raw = wire(result) + b"\n"
            attempt["result_record"] = {"path": str(Path(output) / "RESULT.json"), **pin(result_raw)}
            require(len(result_raw) <= MAX_FILE, "goal result exceeds the unchanged 8 MiB calibration CAS limit")
            attempt["result"] = result
            attempt["originals"] = retain_goal_originals(self.evidence, output, result)
            process = result.get("process", {})
            require(process.get("successful_execution") is True
                    and process.get("owned_tree_closed") is True
                    and process.get("outer_owner_proof_required") is False
                    and result.get("complete_input_custody_unchanged") is True
                    and result.get("absolute_cell_deadline_exceeded") is False
                    and not result.get("interrupted") and not process.get("interrupted")
                    and result.get("status") in ("proved", "refuted", "unknown")
                    and result.get("native", {}).get("goal", {}).get("status") == result["status"],
                    "original goal process, complete input custody, or original deadline remains unsettled")
            require(time.monotonic_ns() <= absolute_deadline_ns,
                    "original goal evidence retention exhausted the cell allowance")
            self.blocked = False
            return {**result, "retained_originals": attempt["originals"]}
        except Exception as exc:
            attempt["failure"] = {"type": type(exc).__name__, "message": str(exc)[:2048]}
            raise ExperimentBlocked("actual native goal infrastructure is not settled") from exc
        finally:
            attempt["ended_ns"] = time.monotonic_ns()


def owned_capture(parent, command, output, label, packet, deadline_ns, evidence):
    """Retain failure output before returning; no retry or renewed deadline."""
    output = Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    left = deadline_ns-time.monotonic_ns()
    require(left > 0, "original cell allowance exhausted before owned dispatch")
    error = None
    try:
        parent.consumer.capture_owned(command, output, label, cwd=output,
            env=parent.environment, timeout=left/1e9, packet=packet)
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc)[:2048]}
    path = output / (label + ".command.json")
    row = decode(read(path)) if path.exists() else None
    originals = {}
    for suffix in ("stdin", "stdout", "stderr", "command.json"):
        path = output / (label + "." + suffix)
        if path.exists():
            raw = read(path)
            originals[suffix] = {**pin(raw), "object_sha256": evidence.put(raw, binary=True)}
    streams_bound = (row is not None and all(name in originals and row.get(name) ==
        {key: originals[name][key] for key in ("bytes", "sha256")}
        for name in ("stdin", "stdout", "stderr"))
        and {key: originals["stdin"][key] for key in ("bytes", "sha256")} == pin(packet))
    if not streams_bound:
        error = error or {"type": "OriginalStreamBindingMismatch",
            "message": "actual original streams or dispatched packet differ from the original owner commitments"}
    owner = (row or {}).get("owner", {})
    complete = (error is None and row is not None and row.get("exit_code") == 0
        and row.get("owner_exit_code") == 0 and row.get("output_finalized") is True
        and row.get("timed_out") is False and owner.get("owned_tree_empty") is True
        and owner.get("closure_proof") == "waitpid_echild"
        and not owner.get("descendants_after_leader_exit") and not owner.get("cancelled")
        and time.monotonic_ns() <= deadline_ns)
    return {"complete": complete, "command": row, "error": error, "originals": originals,
            "all_original_stream_commitments_match": streams_bound}


class PolicyObserver:
    def __init__(self, binding, protocol):
        self.binding, self.protocol = binding, protocol

    def observe(self, state, arm, evidence, output, deadline_ns):
        from tools.qualify_hia_macro_campaign import _json
        self.binding.unchanged()
        output = Path(output)
        output.mkdir(mode=0o700, exist_ok=False)
        worker, policy = (self.protocol["sources"][name] for name in ("policy_worker", "policy"))
        require(pin(read(Path(worker["path"]))) == {key: worker[key] for key in ("bytes", "sha256")},
                "frozen original worker changed")
        request = {"schema": "hepta.hia.agent.production-policy-worker.v1",
            "observer_root": str(self.binding.root), "policy_source": policy["path"],
            "policy_sha256": policy["sha256"], "state": _json(state), "arm": arm,
            "output": str(output / "evidence")}
        capture = owned_capture(self.binding.parent,
            [sys.executable, "-I", "-B", worker["path"]], output / "transport", "policy",
            wire(request), deadline_ns, evidence)
        response_raw = read(output / "transport/policy.stdout", 1 << 20)
        response = decode(response_raw)
        require(response["schema"] == request["schema"] and response["arm"] == arm
                and response["policy_sha256"] == policy["sha256"]
                and response["state_sha256"] == sha256(state).hexdigest(), "original policy response binding changed")
        require(read(output / "evidence/WORKER.json", 1 << 20) == response_raw,
                "complete policy stdout and original worker receipt differ")
        import_objects(evidence, output / "evidence", response["objects"], response["object_bytes"])
        self.binding.unchanged()
        require(capture["complete"] and response["status"] == "completed",
                "actual policy worker did not close within original cell allowance")
        result = response["result"]
        require(result["state_sha256"] == sha256(state).hexdigest()
                and result["arm"] == arm and result["authority"] == "DENY_ALL", "policy authority or state changed")
        return {**result, "owned_process": capture, "child_inventory": response["objects"]}


def provider_worker(request):
    require(type(request) is dict and set(request) == {"schema", "common_source", "provider",
        "binary", "request", "output", "remaining_wall_ns", "remaining_tokens"}
        and request["schema"] == PROVIDER_WORKER_SCHEMA, "closed actual provider worker request required")
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolated provider worker required")
    require(not any(name == "tools" or name.startswith("tools.") or name == "hepta" or name.startswith("hepta.")
                    for name in sys.modules), "only admitted common source may initialize provider dependencies")
    root = Path(request["common_source"])
    require(root.is_absolute() and root.resolve(strict=True) == root, "ordinary common source root required")
    sys.path.insert(0, str(root))
    selected = request["provider"]
    provider = load_role({"sources": {"provider": selected}}, "provider")
    from tools.qualify_hia_macro_campaign import Evidence
    output = Path(request["output"])
    output.mkdir(mode=0o700, exist_ok=False)
    evidence = Evidence(output / "evidence")
    actual = provider.ProductionProvider(request["binary"])
    result = actual.invoke(request["request"], evidence, output / "model",
        remaining_wall_ns=request["remaining_wall_ns"], remaining_tokens=request["remaining_tokens"])
    response = {"schema": PROVIDER_WORKER_SCHEMA, "result": result,
        "provider_blocked_reason": actual.blocked_reason, "objects": evidence.inventory,
        "object_bytes": evidence.byte_size, "request_sha256": sha256(wire(request["request"])).hexdigest()}
    evidence.named("WORKER.json", response)
    require(len(wire(response)) <= 1 << 20, "bounded complete provider worker result required")
    return response


class OwnedProvider:
    def __init__(self, parent, protocol, binary, provider):
        self.parent, self.protocol, self.binary, self.provider = parent, protocol, str(binary), provider
        self.blocked = False
        self.attempts = []

    def invoke(self, request, evidence, output, deadline_ns, tokens):
        require(not self.blocked, "previous original model or usage outcome is unsettled")
        self.blocked = True
        output = Path(output)
        output.mkdir(mode=0o700, exist_ok=False)
        left = deadline_ns-time.monotonic_ns()
        require(left > 0, "original model allowance exhausted")
        message = {"schema": PROVIDER_WORKER_SCHEMA, "common_source": str(self.parent.source),
            "provider": self.protocol["sources"]["provider"], "binary": self.binary,
            "request": request, "output": str(output / "worker"),
            "remaining_wall_ns": left, "remaining_tokens": tokens}
        self.attempts.append({"request_sha256": sha256(wire(request)).hexdigest(),
            "output": str(output), "dispatch_started_ns": time.monotonic_ns()})
        capture = owned_capture(self.parent,
            [sys.executable, "-I", "-B", self.protocol["sources"]["runner"]["path"], "--provider-worker"],
            output / "transport", "provider", wire(message), deadline_ns, evidence)
        response, response_error = None, None
        try:
            response_raw = read(output / "transport/provider.stdout", 1 << 20)
            response = decode(response_raw)
            require(response["schema"] == PROVIDER_WORKER_SCHEMA
                    and response["request_sha256"] == sha256(wire(request)).hexdigest(), "actual provider request binding changed")
            require(read(output / "worker/evidence/WORKER.json", 1 << 20) == response_raw,
                    "complete provider stdout and original worker receipt differ")
            import_objects(evidence, output / "worker/evidence", response["objects"], response["object_bytes"])
        except Exception as exc:
            response_error = {"type": type(exc).__name__, "message": str(exc)[:2048]}
            response = None
        if response is None:
            stream = output / "worker/model/transport/stdout.raw"
            originals, parsed = {}, {}
            for name in ("stdin.raw", "stdout.raw", "stderr.raw"):
                path = stream.parent / name
                if path.exists():
                    original = read(path, 16 << 20)
                    originals[name] = self.provider.store_raw(evidence, original)
                    if name == "stdout.raw":
                        try:
                            parsed = self.provider.parse_stream(original)
                        except Exception as exc:
                            response_error = {"type": type(exc).__name__, "message": str(exc)[:2048]}
            result = {"status": "failed", "answer": None, "usage": parsed.get("usage"),
                "charged_model_tokens": parsed.get("charged_model_tokens"), "recoverable_content_rejection": False,
                "reason": "owned_provider_worker_incomplete", "raw": originals}
        else:
            result = response["result"]
            self.blocked = not (capture["complete"] and response["provider_blocked_reason"] is None)
            if not capture["complete"]:
                result = {**result, "status": "failed", "recoverable_content_rejection": False}
        result = {**result, "owned_process": capture, "worker_response_error": response_error,
            "outer_owned_subtree_terminal": (capture["command"] or {}).get("output_finalized") is True}
        self.attempts[-1].update(status=result["status"], usage=result.get("usage"),
            original_native_thread_observed=result.get("thread_id") is not None,
            actual_provider_http_request_count=None)
        new_file(output / "MODEL.json", result)
        return result


def continuation_state(journal, session, protocol_pin, baseline_cost, evidence, *, selected_model_tokens,
                       proposals_remaining=True):
    """Use only earlier complete observed stages, never an invented use horizon."""
    from hepta.hia_agent_macro_policy import STATE_SCHEMA
    completed = [row for row in journal.entries if row["status"] == "completed"]
    phases = {name: sum(row["wall_ns"] for row in completed if row["phase"] == name)
              for name in ("model", "search", "verification", "emission", "evaluation")}
    support = {"schema": "hepta.hia.agent.production-forecast-support.v1",
        "event_receipts": [row["receipt_sha256"] for row in journal.entries],
        "observed_complete_phase_ns": phases, "baseline_registered_batch_ns": baseline_cost,
        "candidate_future_cost_unknown": True, "deployed_invocation_horizon": None,
        "forecast_method": "repeat the preceding complete observed pipeline plus one measured baseline batch",
        "forecast_is_observed_benefit": False}
    plans = []
    if proposals_remaining and all(value > 0 for value in phases.values()) and selected_model_tokens is not None:
        plans.append({"id": "another_proposal", "actions": ["propose", "verify", "emit", "evaluate", "stop"],
            "remaining_cost_ns": sum(phases.values())+baseline_cost,
            "uncertainty_ns": max(phases.values()), "model_tokens": selected_model_tokens,
            "support_sha256": evidence.put(support)})
    installation = session.manifest["installation"]
    return wire({"schema": STATE_SCHEMA, "context_sha256": session.context["sha256"],
        "objective_sha256": sha256(wire(OBJECTIVE)).hexdigest(), "agent_sha256": protocol_pin["sha256"],
        "installation": {**{key: installation[key] for key in ("worker_sha256", "backend_sha256")},
                         "catalog_sha256": session.catalog_sha256},
        "generation": len(journal.entries)+1, "budget": BUDGET, "ledger": deepcopy(journal.entries),
        "stop_remaining_ns": baseline_cost, "plans": plans})


def run_cell(parent, task, goal, observer, provider, protocol, protocol_pin, evidence, arm, output):
    from tools.qualify_hia_macro_campaign import Journal, CapturingSession, ledger_totals
    from tools.hia_agent_native_qualification import ToolClient
    output = Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    journal = Journal(evidence, arm, task["public"]["id"], BUDGET)
    deadline = journal.origin+BUDGET["wall_ns"]
    provider_start = len(provider.attempts)
    goal_start = len(goal.attempts)
    cell = None
    history, rounds, detail = [], [], {}
    status, decision, correct = "failed", "HOLD", False
    try:
        def open_mcp():
            nonlocal cell
            cell = parent.open_cell(output / "mcp", deadline, max_calls=192)
            journal.client = ToolClient(cell.call, catalog_path=parent.source / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")
            return {"catalog_sha256": cell.catalog_sha, "namespace": cell.namespace, "actual_tools": cell.report["actual_tools"]}
        journal.run("setup", "open exact installed MCP parent", open_mcp)
        def discovery():
            journal.session = CapturingSession(journal.client, evidence, prefix=cell.request_prefix)
            return journal.session.discovery
        journal.run("discovery", "read actual installed manifest", discovery)
        session = journal.session
        grammar = journal.run("discovery", "read actual normative grammar", lambda:
            session.read(session.manifest["resources"]["assembly_grammar"]).decode())
        workload = task["hidden"]["workload"]
        limits = {"max_candidates": 3, "max_model_tokens": 32768, "max_total_wall_ms": 180000,
                  "max_native_wall_ms": 10000, "max_memory_bytes": "536870912"}
        journal.run("setup", "freeze original workload", lambda: session.freeze(workload, budget=limits))
        baseline = journal.run("search", "import unmodified production leaf", lambda: session.import_program(task["public"]["baseline"]))
        require(baseline["sha256"] == task["public"]["baseline_sha256"], "MCP canonical baseline differs")
        journal.run("setup", "freeze baseline and strict objective", lambda: session.freeze(
            workload, baseline=baseline, objective=OBJECTIVE, budget=limits))
        journal.run("discovery", "inspect actual installed baseline", lambda: session.client.result("hia_inspect",
            session.arguments(mutable=False, program=baseline, view="summary")))
        baseline_goal = journal.run("verification", "independent native baseline goal", lambda:
            goal.assess(task["public"]["baseline"], absolute_deadline_ns=deadline, output=output / "baseline-goal"))
        require(baseline_goal["status"] == "proved", "original goal remains unproved")
        base_check = journal.run("verification", "prove baseline core and identity", lambda:
            session.verify(baseline, base=baseline, claims=["core_admission", "behavior_equivalence"]))
        require(proof_status(base_check, ["core_admission", "behavior_equivalence"]) == "proved", "baseline proof incomplete")
        base_build = journal.run("emission", "emit actual baseline", lambda:
            session.emit(baseline, receipts=[base_check["verification_receipt"]]))
        def native_check(candidate, build):
            return session.verify(candidate, subject={"kind": "native_artifact", "backend_profile": session.backend,
                "native_artifact": build["native_artifact"], "build_receipt": build["build_receipt"]},
                claims=["encoding_check", "lowering_refinement"])
        base_native = journal.run("verification", "prove actual baseline encoding and lowering", lambda: native_check(baseline, base_build))
        require(proof_status(base_native, ["encoding_check", "lowering_refinement"]) == "proved", "baseline native proof incomplete")
        base_receipts = [base_check["verification_receipt"], base_native["verification_receipt"]]
        base_evaluation = journal.run("evaluation", "measure same baseline on frozen workload", lambda:
            session.evaluate(base_build, base_build, receipts=base_receipts))
        require(base_evaluation["planned_workload_complete"] and base_evaluation["termination_confirmed"]
                and base_evaluation["outcome"] in ("improved", "unchanged", "regressed"), "baseline workload incomplete")
        baseline_measurement = journal.run("evaluation", "retain original baseline measurements", lambda:
            session.read_json(base_evaluation["measurements"]))
        baseline_cost = max(int(baseline_measurement["baseline_value"]), int(baseline_measurement["candidate_value"]))
        detail.update(baseline_goal=baseline_goal, baseline=baseline, baseline_build=base_build,
                      baseline_measurement=baseline_measurement, baseline_eligible=True)
        correct, decision = True, "RETAIN"
        for index in range(3):
            costs = observed_costs(journal, ledger_totals)
            require(costs["costs_complete"] and costs["remaining_wall_ns"] > 0
                    and costs["remaining_model_tokens"] > 0, "complete original model allowance required")
            if index:
                journal.run("controller", "capture actual pre-decision costs", lambda: {"round": index})
                state = continuation_state(journal, session, protocol_pin, baseline_cost, evidence,
                    selected_model_tokens=rounds[-1].get("charged_model_tokens"))
                advice = journal.run("controller", "observe actual adaptive policy", lambda:
                    observer.observe(state, arm, evidence, output / ("policy-"+str(index)), deadline))
                detail.setdefault("policy_observations", []).append(advice)
                require(advice["status"] == "ADVISORY", "actual continuation policy is blocked")
                if advice["selected_id"] == "abstain":
                    break
                require(advice["selected_id"] == "another_proposal" and advice["next_action"] == "propose",
                        "policy selected an undisclosed action")
                costs = observed_costs(journal, ledger_totals)
            request = provider.provider.request_document(task["public"], history, costs, grammar, round_index=index)
            saved = []
            def propose():
                result = provider.invoke(request, evidence, output / ("proposal-"+str(index)), deadline,
                                         costs["remaining_model_tokens"])
                saved.append(result)
                return result
            try:
                model = journal.run("model", "actual fresh native CLI proposal", propose, model=True)
            except Exception:
                if not saved or not saved[0].get("recoverable_content_rejection"):
                    raise
                model = saved[0]
            rounds.append(model)
            answer = model.get("answer")
            if answer is None:
                history.append(public_feedback(index, "rejected", observed_costs(journal, ledger_totals),
                    error="provider_content_rejected"))
                continue
            if answer["disposition"] == "keep_existing":
                history.append(public_feedback(index, "keep_existing", observed_costs(journal, ledger_totals)))
                break
            candidate = None
            core = equiv = encoding = goal_status = "not_attempted"
            measurement = None
            error = None
            try:
                error = "candidate_import_rejected"
                def import_candidate():
                    source = session.artifact(answer["assembly"])
                    return session.client.call("hia_candidate", session.arguments(change={
                        "kind": "import", "format": "hia-asm.v1", "source": source}), expected_status=None)
                imported = journal.run("search", "import actual Agent assembly", import_candidate)
                candidate = admitted_candidate(imported)
                core_document = journal.run("search", "read actual imported Core", lambda: session.read_json(candidate))
                error = "candidate_structure_changed"
                if not same_structure(task["public"]["baseline"], core_document):
                    raise CandidateRejected(error)
                error = "candidate_goal_unproved"
                candidate_goal = journal.run("verification", "independent native candidate goal", lambda:
                    goal.assess(core_document, absolute_deadline_ns=deadline, output=output / ("goal-"+str(index))))
                goal_status = candidate_goal["status"]
                if goal_status != "proved":
                    raise CandidateRejected(error)
                error = "candidate_equivalence_unproved"
                check = journal.run("verification", "prove actual candidate equivalence", lambda:
                    session.verify(candidate, base=baseline, claims=["core_admission", "behavior_equivalence"]))
                equiv = proof_status(check, ["core_admission", "behavior_equivalence"])
                core = proof_status({"checks": [next(row for row in check["checks"] if row["claim"] == "core_admission")]},
                                    ["core_admission"])
                if equiv != "proved":
                    raise CandidateRejected(error)
                build = journal.run("emission", "emit actual candidate", lambda:
                    session.emit(candidate, receipts=[check["verification_receipt"]]))
                error = "candidate_encoding_unproved"
                encoded = journal.run("verification", "prove actual candidate encoding and lowering", lambda: native_check(candidate, build))
                encoding = proof_status(encoded, ["encoding_check", "lowering_refinement"])
                if encoding != "proved":
                    raise CandidateRejected(error)
                error = "candidate_measurement_incomplete"
                evaluation = journal.run("evaluation", "measure complete actual candidate workload", lambda:
                    session.evaluate(base_build, build, receipts=[check["verification_receipt"], encoded["verification_receipt"]]))
                require(evaluation["termination_confirmed"] is True, "actual evaluation termination remains unsettled")
                require(evaluation["outcome"] in ("improved", "unchanged", "regressed", "incorrect", "inconclusive", "budget_exceeded"),
                        "original evaluation disposition required")
                if not evaluation["planned_workload_complete"] or evaluation["outcome"] in ("incorrect", "inconclusive", "budget_exceeded"):
                    raise CandidateRejected(error)
                measurement = journal.run("evaluation", "retain actual candidate measurements", lambda:
                    session.read_json(evaluation["measurements"]))
                detail.setdefault("eligible_candidates", []).append({"candidate": candidate, "goal": candidate_goal,
                    "verification": check, "encoding": encoded, "build": build,
                    "evaluation": evaluation, "measurement": measurement,
                    "adoption_allowed": False, "reason": "original strict net-benefit contract and complete deployment horizon remain unsatisfied"})
                error = None
            except CandidateRejected as exc:
                if goal.blocked or cell.transport.poisoned or provider.blocked or time.monotonic_ns() >= deadline:
                    raise
                error = exc.code
                journal.run("controller", "retain actual rejected candidate", lambda:
                    {"public_code": error, "private_failure": {"type": type(exc).__name__, "message": str(exc)[:2048]}},
                    expected_status="rejected")
            history.append(public_feedback(index, "propose" if error is None else "rejected",
                observed_costs(journal, ledger_totals), candidate=None if candidate is None else candidate["sha256"],
                core=core, goal=goal_status, equivalence=equiv, encoding=encoding, measurement=measurement, error=error))
        # Even a model retaining the original leaves a measured policy decision.
        if not detail.get("policy_observations") or detail["policy_observations"][-1]["selected_id"] != "abstain":
            journal.run("controller", "capture final actual costs", lambda: {"rounds": len(rounds)})
            state = continuation_state(journal, session, protocol_pin, baseline_cost, evidence,
                selected_model_tokens=rounds[-1].get("charged_model_tokens") if rounds else None,
                proposals_remaining=False)
            advice = journal.run("controller", "observe terminal adaptive policy", lambda:
                observer.observe(state, arm, evidence, output / "policy-terminal", deadline))
            detail.setdefault("policy_observations", []).append(advice)
            require(advice["status"] == "ADVISORY" and advice["selected_id"] == "abstain",
                    "terminal policy cannot authorize an unregistered extra proposal")
        status = "completed"
    except Exception as exc:
        detail["failure"] = {"type": type(exc).__name__, "message": str(exc)[:2048]}
        decision = "HOLD"
    finally:
        journal.session = None
        try:
            terminal = []
            def close():
                result = cell.close(failed=status != "completed") if cell is not None else None
                terminal.append(result)
                if result is not None:
                    require(result["status"] == "CLOSED_ACTUAL_MCP_AND_ORIGINAL_JOBS", "actual MCP or native jobs did not close")
                return result
            journal.close(close)
            detail["terminal"] = terminal[0] if terminal else None
        except Exception as exc:
            detail["close_failure"] = {"type": type(exc).__name__, "message": str(exc)[:2048]}
            status, decision = "failed", "HOLD"
    totals = ledger_totals(journal.entries)
    if not totals["complete"] or totals["observed_wall_ns"] > BUDGET["wall_ns"] or totals["observed_model_tokens"] > BUDGET["model_tokens"]:
        status, decision = "failed", "HOLD"
    result = {"schema": SCHEMA, "arm": arm, "task_id": task["public"]["id"], "purpose": "calibration",
        "status": status, "decision": decision, "baseline_eligible": correct,
        "original_budget": BUDGET, "actual_costs": totals, "ledger": journal.entries,
        "measurement_endpoint_ns": journal.cursor-journal.origin, "provider_rounds": rounds,
        "public_history": history, "detail": detail, "actual_tool_names": sorted({row["tool"] for row in journal.client.records}) if journal.client else [],
        "provider_attempts": deepcopy(provider.attempts[provider_start:]),
        "native_goal_attempts": deepcopy(goal.attempts[goal_start:]),
        "actual_native_cli_completed_turns_observed": sum(row.get("original_native_thread_observed") is True
                                                for row in provider.attempts[provider_start:]),
        "actual_provider_http_request_count": None,
        "actual_mcp_protocol": "unchanged R7 native stdio proxy and installed eleven-tool service",
        "adoption_calls": 0, "rollback_calls": 0, "monetary_model_cost": None,
        "model_filesystem_oracle_isolation_proved": False, "heldout_eligible": False,
        "p1_acceptance": "HOLD", "economic_advantage_established": False,
        "scope": "actual known production calibration; no unseen cohort, whole-parent deployment or NDU economic claim"}
    result["receipt_sha256"] = evidence.put(result)
    new_file(output / "CELL.json", result)
    return result


def run(args):
    started = time.monotonic_ns()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "run with Python -I -B")
    require(not any(name == "hepta" or name.startswith("hepta.") or name == "tools" or name.startswith("tools.")
                    for name in sys.modules), "the original parent reader must perform the first Hepta imports")
    protocol, protocol_pin = load_protocol(args.protocol)
    output = Path(args.output).absolute()
    require(output.parent.resolve(strict=True) == output.parent, "ordinary experiment output parent required")
    output.mkdir(mode=0o700, exist_ok=False)
    report = {"schema": SCHEMA, "status": "HOLD", "protocol": protocol_pin, "cells": [],
              "purpose": "calibration", "heldout_eligible": False, "p1_acceptance": "HOLD"}
    evidence = None
    try:
        mcp = load_role(protocol, "mcp")
        parent = mcp.admit_parent(args.runtime, args.hepta, args.parent, args.parent_sha256, output / "parent")
        # Only now may imports resolve through the exact admitted D411 tree.
        from tools.qualify_hia_macro_campaign import Evidence
        evidence = Evidence(output / "evidence")
        task_module = load_role(protocol, "task")
        task = task_module.load_directory_alnum_task(args.registration)
        require(task["registration"]["heldout_eligible"] is False and task["public"]["purpose"] == "calibration"
                and task["public"]["budget"]["wall_ns"] == BUDGET["wall_ns"]
                and task["public"]["budget"]["model_tokens"] == BUDGET["model_tokens"], "exact original calibration required")
        observer_module = load_role(protocol, "observer")
        observer_binding = observer_module.prepare_observer(parent, output / "observer",
            adapter_module=mcp, expected_adapter_sha256=protocol["sources"]["mcp"]["sha256"],
            deadline_ns=time.monotonic_ns()+300_000_000_000)
        observer = PolicyObserver(observer_binding, protocol)
        goal_module = load_role(protocol, "goal")
        goal = OwnedGoal(goal_module.admit_goal(parent, observer_binding, protocol["sources"]["task"]["path"],
            protocol["sources"]["task"]["sha256"], output / "goal"), evidence)
        proposer = OwnedProvider(parent, protocol, args.codex_binary, load_role(protocol, "provider"))
        shared = {"wall_ns": time.monotonic_ns()-started, "scope": "all actual common input, installed parent and observer preparation",
            "allocation_denominator": 2, "allocation_numerator_per_arm": 1,
            "included_in_cell_intervals": False, "parent": parent.report,
            "observer": observer_binding.report, "task_registration_sha256": task["registration_sha256"]}
        report["shared_preparation"] = shared
        campaign_blocked = False
        for arm in ARMS:
            if campaign_blocked or proposer.blocked or goal.blocked:
                report["cells"].append({"arm": arm, "status": "not_attempted",
                    "reason": "previous original cell, process, input custody, or usage remains unsettled", "provider_attempts": []})
                continue
            actual_cell = run_cell(parent, task, goal, observer, proposer, protocol,
                protocol_pin, evidence, arm, output / arm)
            report["cells"].append(actual_cell)
            campaign_blocked = actual_cell["status"] != "completed"
        parent.unchanged()
        observer_binding.unchanged()
        require(load_protocol(args.protocol)[1] == protocol_pin, "experiment protocol changed")
        report["status"] = "CALIBRATION_COMPLETED" if all(row["status"] == "completed" for row in report["cells"]) else "HOLD"
    except Exception as exc:
        report["failure"] = {"type": type(exc).__name__, "message": str(exc)[:4096]}
    finally:
        if evidence is not None:
            report["objects"] = evidence.inventory
            report["object_bytes"] = evidence.byte_size
    report["campaign_wall_ns"] = time.monotonic_ns()-started
    report["unknown_costs"] = ["model tariff/invoice", "deployment invocation horizon", "actual unseen task cohort"]
    new_file(output / "EXPERIMENT.json", report)
    return report


def main():
    os.umask(0o077)
    if sys.argv[1:] == ["--provider-worker"]:
        raw = sys.stdin.buffer.read((1 << 20)+1)
        require(0 < len(raw) <= 1 << 20, "bounded original provider worker input")
        sys.stdout.buffer.write(wire(provider_worker(decode(raw)))+b"\n")
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--roles", required=True, type=Path)
    freeze.add_argument("--output", required=True, type=Path)
    execute = sub.add_parser("run")
    for name in ("protocol", "runtime", "hepta", "parent", "registration", "codex-binary", "output"):
        execute.add_argument("--"+name, required=True, type=Path)
    execute.add_argument("--parent-sha256", required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        value = freeze_protocol(decode(read(args.roles.absolute())), args.output)
        print(json.dumps({"protocol": str(args.output), "sources": len(value["sources"])}))
        return 0
    value = run(args)
    print(json.dumps({"status": value["status"], "p1_acceptance": value["p1_acceptance"], "output": str(args.output)}))
    return 0 if value["status"] == "CALIBRATION_COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
