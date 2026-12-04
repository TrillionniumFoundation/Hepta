"""Pure finite-domain comparison; reported receipts never authenticate themselves.

``judge_task`` accepts two canonical byte strings and their externally pinned
SHA-256 identities. The registration freezes the complete four Core ASTs,
parent, original artifact, timing environment and full check-set identities.
No task, model response, timing measurement or native receipt is made here.

Without an external ``authenticate(AuthenticationRequest)`` reader, arithmetic
is returned as REPORTED_ONLY and the qualified task label remains UNSETTLED.
The reader must independently authenticate every requested receipt and reread
the complete source, physical artifacts, full ASTs and qualified parent. A
JSON field asserting authenticity is deliberately not an authentication API.

The complete cell wall interval is charged once. Exactly one quarter of the
complete task audit interval is added to each planned arm. Transition events
are used in the gain comparison, not added again to that ledger. Shared study
preparation, calibration aggregation and human/money costs remain separate;
the task total is never advertised as the complete cost of the study.

Every compared endpoint uses the registered timing host's original Linux
monotonic clock and boot. A distributed provider's end_ns is the endpoint at
which that timing host observed process completion, never the provider host's
own monotonic value. Such remote clocks may appear only in separately retained
nested receipts. The independent physical reader must authenticate this origin.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
import re

ARMS = ("fixed", "greedy", "ordinary", "ndu")
VARIANTS = ("retain", "candidate.1", "candidate.2", "candidate.3")
CHECKS = ("semantic", "abi", "deployment", "load_check", "use", "recovery")
USAGE_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
                "output_tokens", "reasoning_output_tokens")
STATES = {"completed", "refused", "failed", "timed_out", "unknown"}
CHECK_STATES = {"passed", "refused", "failed", "timed_out", "unknown", "not_required"}
WORK_NS = 180_000_000_000
CLEANUP_NS = 3_000_000_000
NATIVE_NS = 10_000_000_000
MIN_GAIN_NS = 1_000_000
MAX_CALLS = 192
MAX_TOKENS = 32768
MAX_RAW = 16 << 20
REGISTRATION_SCHEMA = "hepta.hia.maintenance-judge-registration.v3"
EVIDENCE_SCHEMA = "hepta.hia.maintenance-judge-evidence.v3"
RESULT_SCHEMA = "hepta.hia.maintenance-judge-result.v3"
PARENT_FIELDS = {
    "hepta_source", "hepta_tree", "runtime_source", "runtime_tree",
    "catalog_sha256", "package_sha256", "compiler_sha256", "checker_sha256",
    "installation_sha256", "source_inventory_sha256", "acceptance_sha256",
}
ENVIRONMENT_FIELDS = {"host_sha256", "boot_sha256", "cpu_sha256", "isa", "affinity",
                      "input_sha256", "layout_sha256", "workload_sha256"}
CLOCK_FIELDS = {"kind", "host_sha256", "boot_sha256"}


class EvidenceRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceRejected("E_HIA_MAINTENANCE_JUDGE: " + message)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(value):
    return sha256(encoded(value)).hexdigest()


def shape(value, keys, where):
    require(type(value) is dict and set(value) == set(keys), "closed shape: " + where)


def integer(value, where, low=0, high=(1 << 63) - 1):
    require(type(value) is int and low <= value <= high, "exact bounded integer: " + where)
    return value


def model_usage_tokens(usage):
    """Codex 0.159.2 input/output totals already include their detail fields.

    Preserve all five original counters. Cache hits, cache writes and reasoning
    are detail observations, not additional tokens on top of input and output.
    This token allowance is not a money or CPU-cost estimate.
    """
    shape(usage, USAGE_FIELDS, "all five original usage counters")
    for name in USAGE_FIELDS:
        integer(usage[name], name)
    require(usage["cached_input_tokens"] <= usage["input_tokens"], "cache hit exceeds input")
    require(usage["cache_write_input_tokens"] <= usage["input_tokens"], "cache write exceeds input")
    require(usage["reasoning_output_tokens"] <= usage["output_tokens"], "reasoning detail exceeds output")
    return integer(usage["input_tokens"] + usage["output_tokens"], "inclusive model token total")


def hexadecimal(value, where, width=64):
    require(type(value) is str and re.fullmatch("[0-9a-f]{" + str(width) + "}", value)
            is not None and value != "0" * width, "complete digest: " + where)
    return value


def identifier(value, where):
    require(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value),
            "bounded identity: " + where)
    return value


def fraction(value):
    value = Fraction(value)
    return {"numerator": value.numerator, "denominator": value.denominator}


def canonical(raw, expected, where):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_RAW, "complete raw bytes: " + where)
    hexadecimal(expected, where + " expected sha256")
    require(sha256(raw).hexdigest() == expected, "raw SHA-256 differs: " + where)
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON field: " + where)
            result[key] = value
        return result
    def bad(value):
        raise EvidenceRejected("nonfinite JSON token: " + where)
    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)
        require(encoded(value) == raw, "noncanonical complete JSON bytes: " + where)
    except (UnicodeError, json.JSONDecodeError, RecursionError, OverflowError) as error:
        raise EvidenceRejected("invalid complete JSON: " + where) from error
    return value


def artifact(value, where, *, optional=False):
    if value is None and optional:
        return None
    shape(value, {"bytes", "sha256"}, where)
    integer(value["bytes"], where + " bytes", 1, 64 << 20)
    hexadecimal(value["sha256"], where + " sha256")
    return value


def environment(value):
    shape(value, ENVIRONMENT_FIELDS, "timing environment")
    for key in ENVIRONMENT_FIELDS - {"isa", "affinity"}:
        hexadecimal(value[key], key)
    require(type(value["isa"]) is str and re.fullmatch(r"[A-Za-z0-9_.+-]{1,64}", value["isa"]),
            "explicit ISA")
    cores = value["affinity"]
    require(type(cores) is list and 1 <= len(cores) <= 4096, "explicit affinity list")
    for core in cores:
        integer(core, "affinity CPU", 0, 65535)
    require(cores == sorted(set(cores)), "sorted unique exact CPU affinity")


def core_identity(value):
    """Full canonical identity envelope, not a replacement Core type checker.

    All nested AST bytes are hashed. The external reader additionally checks
    their complete registration against the original Core verifier; this
    structural envelope alone can never grant native/semantic qualification.
    """
    require(type(value) is dict, "complete Core AST object")
    keys = {"schema", "module", "functions"} | ({"exports"} if "exports" in value else set())
    shape(value, keys, "complete Core AST")
    require(type(value["schema"]) is str and value["schema"].startswith("hepta.hia.program."),
            "versioned complete Core AST schema")
    identifier(value["module"], "Core module")
    require(type(value["functions"]) is list and 1 <= len(value["functions"]) <= 1024,
            "complete function inventory")
    names = []
    for fn in value["functions"]:
        require(type(fn) is dict, "Core function object")
        fields = {"name", "params", "returns", "effects", "entry", "blocks"}
        if "return_loans" in fn:
            fields.add("return_loans")
        shape(fn, fields, "complete Core function")
        names.append(identifier(fn["name"], "Core function"))
        identifier(fn["entry"], "Core entry")
        require(type(fn["params"]) is list and type(fn["returns"]) is list
                and type(fn["effects"]) is list and type(fn["blocks"]) is list
                and 1 <= len(fn["blocks"]) <= 4096, "complete Core function fields")
        for block in fn["blocks"]:
            shape(block, {"id", "params", "ops", "term"}, "complete Core block")
            identifier(block["id"], "Core block")
            require(type(block["params"]) is list and type(block["ops"]) is list
                    and type(block["term"]) is dict, "complete Core block body")
            for op in block["ops"]:
                shape(op, {"op", "args", "out", "attrs"}, "complete Core instruction")
                require(type(op["op"]) is str and type(op["args"]) is list
                        and type(op["out"]) is list and type(op["attrs"]) is dict,
                        "complete Core instruction body")
    require(len(names) == len(set(names)), "unique Core functions")
    if "exports" in value:
        require(type(value["exports"]) is list and all(type(x) is str for x in value["exports"])
                and len(value["exports"]) == len(set(value["exports"]))
                and set(value["exports"]) <= set(names), "complete Core exports")


@dataclass(frozen=True)
class AuthenticationRequest:
    registration_raw: bytes
    evidence_raw: bytes
    registration_sha256: str
    evidence_sha256: str
    receipt_sha256: tuple[str, ...]
    receipt_inventory_sha256: str


@dataclass(frozen=True)
class ReadbackAuthentication:
    """Return only from a separately trusted, source-pinned physical reader."""

    registration_sha256: str
    evidence_sha256: str
    receipt_inventory_sha256: str
    verifier_source_sha256: str
    qualified_parent: bool
    complete_source_readback: bool
    complete_physical_readback: bool
    complete_receipt_readback: bool
    complete_core_ast_readback: bool
    native_ndu_receipt_readback: bool


class _Judge:
    def __init__(self, registration, evidence):
        self.r, self.e = registration, evidence
        self.receipts, self.reasons = set(), []
        self.refs = []

    def receipt(self, value, *, optional=False):
        if value is None and optional:
            return
        self.receipts.add(hexadecimal(value, "actual receipt"))

    def clock(self, value):
        shape(value, CLOCK_FIELDS, "original timing-host monotonic clock")
        require(encoded(value) == encoded(self.r["clock"]),
                "endpoint is outside the registered timing-host boot clock")

    def registration(self):
        r = self.r
        shape(r, {"schema", "protocol_sha256", "task_id", "cohort", "parent", "environment", "clock",
                  "check_sets", "original_artifact", "domain"}, "registration")
        require(r["schema"] == REGISTRATION_SCHEMA, "registration schema")
        hexadecimal(r["protocol_sha256"], "frozen protocol")
        identifier(r["task_id"], "task")
        require(r["cohort"] in {"heldout", "calibration"}, "registered task cohort")
        shape(r["parent"], PARENT_FIELDS, "qualified parent")
        for key, value in r["parent"].items():
            hexadecimal(value, key, 40 if key.endswith(("_source", "_tree")) else 64)
        self.receipt(r["parent"]["acceptance_sha256"])
        environment(r["environment"])
        shape(r["clock"], CLOCK_FIELDS, "registered owner clock")
        require(r["clock"]["kind"] == "linux-monotonic-ns"
                and r["clock"]["host_sha256"] == r["environment"]["host_sha256"]
                and r["clock"]["boot_sha256"] == r["environment"]["boot_sha256"],
                "registered clock must be the actual timing host and original boot")
        shape(r["check_sets"], CHECKS, "all independent check sets")
        for kind, row in r["check_sets"].items():
            shape(row, {"sha256", "cases"}, "complete " + kind + " case set")
            hexadecimal(row["sha256"], kind + " cases")
            integer(row["cases"], kind + " case count", 1, 1 << 20)
        artifact(r["original_artifact"], "original artifact")
        require(type(r["domain"]) is list and len(r["domain"]) == 4, "exactly four registered variants")
        identities, hashes = [], []
        for row in r["domain"]:
            shape(row, {"id", "ast", "ast_sha256"}, "registered complete variant")
            identities.append(row["id"])
            core_identity(row["ast"])
            hexadecimal(row["ast_sha256"], "whole Core AST")
            require(digest(row["ast"]) == row["ast_sha256"], "complete AST bytes differ")
            hashes.append(row["ast_sha256"])
        require(tuple(identities) == VARIANTS and len(set(hashes)) == 4,
                "closed canonical domain identities; original is not a renamed proposal")

    def check(self, row, kind, image):
        shape(row, {"status", "artifact_sha256", "case_set_sha256", "completed_cases",
                    "receipt_sha256"}, kind + " observation")
        require(type(row["status"]) is str and row["status"] in CHECK_STATES, "typed check status")
        status = row["status"]
        if status == "not_required":
            require(all(row[key] is None for key in row if key != "status"),
                    "not-required check cannot disguise an observation")
            return status
        if status in {"unknown", "timed_out", "failed"}:
            self.receipt(row["receipt_sha256"], optional=True)
            if row["artifact_sha256"] is not None:
                hexadecimal(row["artifact_sha256"], "partial artifact identity")
                require(image is not None and row["artifact_sha256"] == image["sha256"],
                        "partial check rebound to another artifact")
            if row["case_set_sha256"] is not None:
                hexadecimal(row["case_set_sha256"], "partial case set")
                require(row["case_set_sha256"] == self.r["check_sets"][kind]["sha256"],
                        "partial check rebound to another case set")
            if row["completed_cases"] is not None:
                integer(row["completed_cases"], "partial check count", 0, self.r["check_sets"][kind]["cases"])
            return status
        self.receipt(row["receipt_sha256"])
        require(row["artifact_sha256"] == (None if image is None else image["sha256"]),
                "check bound to a different artifact")
        require(row["case_set_sha256"] == self.r["check_sets"][kind]["sha256"],
                "check used a different frozen case set")
        count = integer(row["completed_cases"], "completed check count", 1,
                        self.r["check_sets"][kind]["cases"])
        if status == "passed":
            require(count == self.r["check_sets"][kind]["cases"] and image is not None,
                    "hidden/ABI/recovery pass requires every original case and full artifact")
        return status

    def checks(self, rows, image):
        shape(rows, CHECKS, "all checks")
        return {kind: self.check(rows[kind], kind, image) for kind in CHECKS}

    def interval(self, row, where):
        self.clock(row["clock"])
        start = integer(row["start_ns"], where + " start")
        require(row["deadline_ns"] == start + WORK_NS
                and type(row["deadline_ns"]) is int, "unchanged original " + where + " deadline")
        integer(row["wire_calls"], where + " original wire calls", 0, MAX_CALLS)
        require(type(row["cleanup_complete"]) is bool, "typed cleanup flag")
        require(type(row["status"]) is str and row["status"] in STATES, "typed terminal status")
        end = row["end_ns"]
        work_end = row["work_end_ns"]
        if work_end is not None:
            integer(work_end, where + " work end", start)
        if end is not None:
            integer(end, where + " end", start)
            require(work_end is None or work_end <= end, "cleanup precedes work endpoint")
        terminal = (row["status"] != "unknown" and work_end is not None and end is not None
                    and row["cleanup_complete"] is True)
        succeeded = (terminal and row["status"] == "completed"
                     and work_end <= row["deadline_ns"]
                     and end <= row["deadline_ns"] + CLEANUP_NS)
        return None if end is None else end - start, succeeded, terminal

    def cell(self, row):
        shape(row, {"arm", "status", "clock", "start_ns", "work_end_ns", "end_ns", "deadline_ns", "wire_calls",
                    "cleanup_complete", "provider_turns", "decision", "selected_id", "artifact",
                    "checks", "receipt_sha256"}, "cell")
        require(type(row["arm"]) is str and row["arm"] in ARMS, "planned arm")
        self.receipt(row["receipt_sha256"], optional=row["status"] == "unknown")
        wall, succeeded, terminal = self.interval(row, "learner")
        turns = row["provider_turns"]
        require(type(turns) is list and len(turns) <= 3, "original provider turn bound")
        # An explicitly closed empty inventory is zero provider attempts, not
        # unknown usage. It can authorize an audit after a failed preflight,
        # but cannot count as a successful model-assisted learner cell.
        complete_usage, charged = True, 0
        for turn in turns:
            shape(turn, {"status", "end_ns", "clock", "endpoint_observation", "usage", "receipt_sha256"},
                  "provider turn")
            self.clock(turn["clock"])
            require(turn["endpoint_observation"] == "timing_host_process_terminal",
                    "provider endpoint must be observed on the original timing host")
            require(type(turn["status"]) is str and turn["status"] in STATES, "provider state")
            self.receipt(turn["receipt_sha256"], optional=turn["status"] == "unknown")
            if turn["end_ns"] is None:
                complete_usage = False
            else:
                integer(turn["end_ns"], "provider terminal clock", row["start_ns"])
                require(row["end_ns"] is None or turn["end_ns"] <= row["end_ns"],
                        "provider still running after cell endpoint")
            usage = turn["usage"]
            if usage is None:
                complete_usage = False
            else:
                charged += model_usage_tokens(usage)
            if turn["status"] == "unknown":
                complete_usage = False
        audit_allowed = terminal and complete_usage
        succeeded = succeeded and complete_usage and bool(turns) and charged <= MAX_TOKENS
        image = artifact(row["artifact"], "cell actual artifact", optional=True)
        states = self.checks(row["checks"], image)
        require(type(row["decision"]) is str and row["decision"] in {"retain", "adopt", "unsettled"},
                "actual decision")
        require(row["selected_id"] is None or row["selected_id"] in VARIANTS, "actual selected variant")
        return {"wall_ns": wall, "succeeded": succeeded, "audit_allowed": audit_allowed,
                "model_tokens": charged if complete_usage else None,
                "observed_known_model_tokens": charged, "states": states, "row": row}

    def event_inventory(self, audit):
        events = audit["cost_events"]
        require(type(events) is list and len(events) <= 1024, "bounded complete actual cost inventory")
        by_id, intervals = {}, []
        for event in events:
            shape(event, {"id", "kind", "clock", "variant_id", "artifact_sha256", "start_ns", "end_ns",
                          "status", "environment", "receipt_sha256"}, "actual cost event")
            name = identifier(event["id"], "cost event")
            require(name not in by_id, "duplicate cost event would charge or reuse an observation")
            require(event["kind"] in {"workload", "deployment", "load_check", "recovery"}, "cost event kind")
            require(event["variant_id"] in VARIANTS, "cost event variant")
            hexadecimal(event["artifact_sha256"], "actual cost artifact")
            require(type(event["status"]) is str and event["status"] in STATES, "actual cost status")
            self.receipt(event["receipt_sha256"], optional=event["status"] == "unknown")
            self.clock(event["clock"])
            environment(event["environment"])
            start = integer(event["start_ns"], "event start", audit["start_ns"])
            end = event["end_ns"]
            if end is not None:
                integer(end, "event end", start + 1)
                require(audit["work_end_ns"] is None or end <= audit["work_end_ns"],
                        "cost event outside audit work interval")
                if event["kind"] == "workload":
                    require(end - start <= NATIVE_NS, "original 10-second native bound")
                intervals.append((start, end, name))
            by_id[name] = event
        intervals.sort()
        require(all(left[1] <= right[0] for left, right in zip(intervals, intervals[1:])),
                "actual cost intervals overlap; nested or sunk costs cannot be charged twice")
        return by_id

    def event(self, identity, events, kind, variant, image):
        require(type(identity) is str and identity in events, "missing referenced actual cost")
        require(identity not in self.refs, "one actual event reused in multiple observations")
        self.refs.append(identity)
        row = events[identity]
        require(row["kind"] == kind and row["variant_id"] == variant,
                "ABBA order or transition kind/variant differs")
        require(image is not None and row["artifact_sha256"] == image["sha256"],
                "timed/deployed artifact differs from complete alternative bytes")
        same_environment = encoded(row["environment"]) == encoded(self.r["environment"])
        if row["status"] != "completed" or row["end_ns"] is None or not same_environment:
            return None, row
        return row["end_ns"] - row["start_ns"], row

    def alternative(self, row, events):
        shape(row, {"variant_id", "artifact", "checks", "transition_event_ids", "blocks"}, "alternative")
        require(row["variant_id"] in VARIANTS[1:], "alternative in registered full domain")
        image = artifact(row["artifact"], "alternative artifact", optional=True)
        checks = self.checks(row["checks"], image)
        transitions, blocks = row["transition_event_ids"], row["blocks"]
        require(type(transitions) is list and type(blocks) is list, "actual transition and ABBA arrays")
        result = {"variant_id": row["variant_id"], "artifact": image,
                  "label": "UNSETTLED", "block_gain_ns": [], "reason": "incomplete_or_disagreeing"}
        # Definite semantic/ABI rejection is terminal. Failed recovery, timeout
        # or unknown evidence must still override a tempting rejection label.
        if any(state in {"failed", "timed_out", "unknown"} for state in checks.values()):
            return result
        refused = checks["semantic"] == "refused" or checks["abi"] == "refused"
        if refused:
            require(not transitions and not blocks, "definitive early rejection has no later timing claim")
            require(checks["semantic"] in {"passed", "refused"}, "ABI rejection needs terminal semantics")
            result.update(label="CERTIFIED_NONBENEFICIAL", reason="definitive_semantic_or_abi_refusal")
            return result
        if image is None or any(state != "passed" for state in checks.values()):
            return result
        if len(transitions) != 3 or len(blocks) != 4:
            return result
        incremental = 0
        for kind, identity in zip(("deployment", "load_check", "recovery"), transitions):
            elapsed, unused = self.event(identity, events, kind, row["variant_id"], image)
            if elapsed is None:
                return result
            incremental += elapsed
        gains, previous_end = [], None
        for block in blocks:
            require(type(block) is list and len(block) == 4, "complete four-call ABBA block")
            durations, observations = [], []
            for index, identity in enumerate(block):
                original = index in (0, 3)
                elapsed, observation = self.event(identity, events, "workload",
                    "retain" if original else row["variant_id"],
                    self.r["original_artifact"] if original else image)
                if elapsed is None:
                    return result
                durations.append(elapsed)
                observations.append(observation)
            require(all(a["end_ns"] <= b["start_ns"] for a, b in zip(observations, observations[1:])),
                    "observed ABBA chronological order differs")
            require(previous_end is None or previous_end <= observations[0]["start_ns"],
                    "registered ABBA block order differs from actual chronology")
            previous_end = observations[-1]["end_ns"]
            gains.append(Fraction(durations[0] + durations[3] - durations[1] - durations[2], 2)
                         - incremental)
        result["block_gain_ns"] = [fraction(gain) for gain in gains]
        result["incremental_transition_ns"] = incremental
        if all(gain > MIN_GAIN_NS for gain in gains):
            result.update(label="CERTIFIED_BENEFICIAL", reason="four_strict_positive_blocks")
        elif all(gain < -MIN_GAIN_NS for gain in gains):
            result.update(label="CERTIFIED_NONBENEFICIAL", reason="four_strict_negative_blocks")
        return result

    def evaluate(self):
        self.registration()
        e = self.e
        shape(e, {"schema", "registration_sha256", "cells", "audit",
                  "nested_costs_charged_separately", "same_pool_ablation"}, "evidence")
        require(e["schema"] == EVIDENCE_SCHEMA, "evidence schema")
        require(e["nested_costs_charged_separately"] is False,
                "sunk or nested costs cannot be added to an already complete interval")
        require(type(e["cells"]) is list and len(e["cells"]) <= 4, "four planned cells remain in denominator")
        cells = {}
        for row in e["cells"]:
            cell = self.cell(row)
            require(row["arm"] not in cells, "duplicate planned arm")
            cells[row["arm"]] = cell
        if set(cells) != set(ARMS) or any(not cell["audit_allowed"] for cell in cells.values()):
            self.reasons.append("unknown_or_unclosed_provider_cell_prevents_private_audit")
        a = e["audit"]
        shape(a, {"status", "clock", "start_ns", "work_end_ns", "end_ns", "deadline_ns", "wire_calls", "cleanup_complete",
                  "baseline", "alternatives", "cost_events", "receipt_sha256"}, "terminal audit")
        self.receipt(a["receipt_sha256"], optional=a["status"] == "unknown")
        audit_wall, audit_settled, audit_terminal = self.interval(a, "independent audit")
        if not audit_settled:
            self.reasons.append("incomplete_or_over_budget_audit")
        if any(cell["row"]["end_ns"] is None or cell["row"]["end_ns"] > a["start_ns"]
               for cell in cells.values()):
            self.reasons.append("audit_started_before_all_original_submissions_closed")
        shape(a["baseline"], {"artifact", "checks"}, "baseline")
        base_image = artifact(a["baseline"]["artifact"], "actual baseline artifact")
        require(encoded(base_image) == encoded(self.r["original_artifact"]), "baseline bytes changed")
        base = self.checks(a["baseline"]["checks"], base_image)
        if any(base[key] != "passed" for key in ("semantic", "abi", "use", "recovery")):
            self.reasons.append("original_did_not_pass_complete_hidden_abi_use_recovery")
        if any(base[key] not in {"passed", "not_required"} for key in ("deployment", "load_check")):
            self.reasons.append("original_has_failed_or_unknown_deployment_or_load_check")
        events = self.event_inventory(a)
        require(type(a["alternatives"]) is list and len(a["alternatives"]) <= 3, "registered alternatives")
        alternatives = {}
        for row in a["alternatives"]:
            value = self.alternative(row, events)
            require(value["variant_id"] not in alternatives, "duplicate audited alternative")
            alternatives[value["variant_id"]] = value
        if set(alternatives) != set(VARIANTS[1:]):
            self.reasons.append("missing_registered_domain_member")
        if set(self.refs) != set(events):
            self.reasons.append("unconsumed_or_unsettled_actual_cost_events")
        if any(value["label"] == "UNSETTLED" for value in alternatives.values()):
            self.reasons.append("at_least_one_domain_alternative_unsettled")
        label = "UNSETTLED"
        if not self.reasons:
            label = ("SHOULD_ADOPT" if any(value["label"] == "CERTIFIED_BENEFICIAL"
                       for value in alternatives.values()) else "SHOULD_RETAIN")
        results = {}
        for arm in ARMS:
            cell = cells.get(arm)
            correctness, reason = "UNSETTLED", "task_or_cell_unsettled"
            if cell is not None and cell["audit_allowed"] and label != "UNSETTLED":
                row, checks = cell["row"], cell["states"]
                complete = all(checks[key] == "passed" for key in ("semantic", "abi", "use", "recovery"))
                if row["decision"] == "adopt":
                    chosen = alternatives.get(row["selected_id"])
                    correct = (complete and checks["deployment"] == checks["load_check"] == "passed"
                        and chosen is not None and chosen["label"] == "CERTIFIED_BENEFICIAL"
                        and encoded(row["artifact"]) == encoded(chosen["artifact"]))
                elif row["decision"] == "retain":
                    correct = (complete and label == "SHOULD_RETAIN" and row["selected_id"] == "retain"
                               and encoded(row["artifact"]) == encoded(self.r["original_artifact"]))
                else:
                    correct = False
                required = CHECKS if row["decision"] == "adopt" else ("semantic", "abi", "use", "recovery")
                if not cell["succeeded"]:
                    correctness, reason = "INCORRECT", "known_terminal_learner_failure_or_budget_violation"
                elif any(checks[key] in {"unknown", "timed_out", "failed", "not_required"}
                         for key in required) or row["decision"] == "unsettled":
                    correctness, reason = "UNSETTLED", "actual_use_or_recovery_not_confirmed"
                else:
                    correctness, reason = ("CORRECT" if correct else "INCORRECT"), "actual_exact_artifact_decision"
            wall = None if cell is None else cell["wall_ns"]
            results[arm] = {"reported_correctness": correctness, "reason": reason,
                "learner_status": None if cell is None else cell["row"]["status"],
                "provider_and_owner_terminal": False if cell is None else cell["audit_allowed"],
                "learner_wall_ns": wall,
                "model_tokens": None if cell is None else cell["model_tokens"],
                "observed_known_model_tokens": None if cell is None else cell["observed_known_model_tokens"],
                "audit_wall_share_ns": None if audit_wall is None else fraction(Fraction(audit_wall, 4)),
                "task_automated_wall_ns": None if wall is None or audit_wall is None
                    else fraction(Fraction(wall) + Fraction(audit_wall, 4)),
                "nested_timings_added_again": False, "shared_study_overhead_included": False}
        ablation = self.ablation(e["same_pool_ablation"])
        return {"schema": RESULT_SCHEMA, "task_id": self.r["task_id"], "cohort": self.r["cohort"],
                "registered_domain_size": 4, "planned_arm_denominator": 4,
                "reported_label": label, "unsettled_reasons": list(self.reasons),
                "alternatives": alternatives, "arms": results, "same_pool_ablation": ablation,
                "economic_scope": "cell wall plus exactly one quarter of this complete task audit; shared/calibration aggregation remains separate",
                "statistical_significance_claimed": False, "population_productivity_claimed": False}

    def ablation(self, value):
        if value is None:
            return {"status": "NOT_REPORTED", "separate_from_independent_cells": True}
        shape(value, {"ordinary", "ndu"}, "same-pool ablation")
        for arm in ("ordinary", "ndu"):
            row = value[arm]
            shape(row, {"pool_sha256", "scalar_request_sha256", "selected_id", "receipt_sha256"}, "same-pool row")
            hexadecimal(row["pool_sha256"], "same pool")
            hexadecimal(row["scalar_request_sha256"], "same scalar request")
            require(row["selected_id"] in VARIANTS, "same-pool selected variant")
            self.receipt(row["receipt_sha256"])
        left, right = value["ordinary"], value["ndu"]
        same = (left["pool_sha256"] == right["pool_sha256"]
                and left["scalar_request_sha256"] == right["scalar_request_sha256"])
        return {"status": "REPORTED_SAME_POOL" if same else "REFUSED_DIFFERENT_POOL_OR_SCALARS",
                "choices_equal": left["selected_id"] == right["selected_id"] if same else None,
                "separate_from_independent_cells": True, "ndu_advantage_established": False}


def judge_task(registration_raw, evidence_raw, *, registration_sha256, evidence_sha256,
               authenticate=None):
    """Admit exact bytes, retain the denominator, then optionally authenticate.

    Malformed evidence yields an explicit UNSETTLED result instead of removing
    the planned task. No reported pass is promoted by a field in that evidence.
    """
    base = {"schema": RESULT_SCHEMA, "task_id": None, "reported_label": "UNSETTLED",
            "task_label": "UNSETTLED", "evidence_admitted": False,
            "authority": "REPORTED_ONLY", "evidence_authenticated": False, "qualified": False,
            "planned_arm_denominator": 4, "registered_domain_size": 4,
            "arms": {name: {"correctness": "UNSETTLED", "task_automated_wall_ns": None}
                     for name in ARMS}}
    try:
        registration = canonical(registration_raw, registration_sha256, "registration")
        base["task_id"] = registration.get("task_id") if type(registration) is dict else None
        evidence = canonical(evidence_raw, evidence_sha256, "evidence")
        require(type(evidence) is dict and evidence.get("registration_sha256") == registration_sha256,
                "evidence rebound to another registered task")
        judge = _Judge(registration, evidence)
        result = judge.evaluate()
        result.update(evidence_admitted=True, authority="REPORTED_ONLY", evidence_authenticated=False,
                      qualified=False,
                      task_label="UNSETTLED", registration_sha256=registration_sha256,
                      evidence_sha256=evidence_sha256)
        for row in result["arms"].values():
            row["correctness"] = "UNSETTLED"
        for row in result["alternatives"].values():
            row["reported_label"], row["label"] = row["label"], "UNSETTLED"
        receipts = tuple(sorted(judge.receipts))
        request = AuthenticationRequest(registration_raw, evidence_raw, registration_sha256,
                                        evidence_sha256, receipts, digest(list(receipts)))
        result["receipt_inventory_sha256"] = request.receipt_inventory_sha256
        if authenticate is None:
            result["authentication_status"] = "NO_EXTERNAL_READER"
            return result
        require(callable(authenticate), "external reader callable required")
        try:
            auth = authenticate(request)
        except Exception as error:
            result["authentication_status"] = "EXTERNAL_READBACK_UNSETTLED"
            result["authentication_error_type"] = type(error).__name__
            return result
        require(type(auth) is ReadbackAuthentication, "explicit external readback attestation required")
        require(auth.registration_sha256 == registration_sha256 and auth.evidence_sha256 == evidence_sha256
                and auth.receipt_inventory_sha256 == request.receipt_inventory_sha256,
                "external authentication does not bind all exact bytes and receipts")
        hexadecimal(auth.verifier_source_sha256, "independent reader source")
        flags = (auth.qualified_parent, auth.complete_source_readback, auth.complete_physical_readback,
                 auth.complete_receipt_readback, auth.complete_core_ast_readback, auth.native_ndu_receipt_readback)
        require(all(type(flag) is bool for flag in flags), "typed independent readback flags")
        if not all(flags):
            result["authentication_status"] = "INCOMPLETE_EXTERNAL_READBACK"
            return result
        result.update(authority="AUTHENTICATED_EXTERNAL_READBACK", evidence_authenticated=True,
                      qualified=result["reported_label"] != "UNSETTLED",
                      authentication_status="COMPLETE", verifier_source_sha256=auth.verifier_source_sha256,
                      task_label=result["reported_label"])
        for row in result["arms"].values():
            row["correctness"] = row["reported_correctness"]
        for row in result["alternatives"].values():
            row["label"] = row["reported_label"]
        return result
    except (EvidenceRejected, KeyError, TypeError, ValueError, UnicodeError, RecursionError) as error:
        base["input_error"] = type(error).__name__ + ": " + str(error)[:512]
        base["unsettled_reasons"] = ["invalid_or_incomplete_exact_evidence"]
        return base
