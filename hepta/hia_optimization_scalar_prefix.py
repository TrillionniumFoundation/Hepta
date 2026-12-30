"""Explicitly bounded scalar call/CFG observations, including recursive calls.

This is a separate proof relation.  A ``prefix_verified`` result never means
``verified`` and is not an input to either optimized-artifact builder.  Each
request symbolically executes its selected entry for the stated event/depth
limits.  It may prove a short prefix while a longer prefix has a counterexample.
The scalar encoder, canonical Core checker and pinned solver remain trusted;
this module does not establish native refinement or termination.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import time

from . import hia_optimization as scalar
from .hia_program import HIAProgramRejected, WIDTHS, verify_program


SCHEMA = "hepta.hia.scalar-recursive-prefix-verification.v1"
PROFILE = "hia.optimization.scalar-recursive-prefix.v8-v9.v1"
LIMIT_SCHEMA = "hepta.hia.scalar-recursive-prefix-limits.v1"
POLICY_SCHEMA = "hepta.hia.scalar-recursive-prefix-policy.v1"
DEFAULT_LIMITS = {"schema": LIMIT_SCHEMA, "event_limit": 32, "call_depth_limit": 8}
DEFAULT_POLICY = {"schema": POLICY_SCHEMA, "target": "x86_64-unknown-linux-gnu",
                  "timeout_ms": 5000, "max_scalar_operations": 4096,
                  "max_states": 256, "max_obligations": 1024,
                  "preconditions": []}
MAX_QUERY_BYTES = 2 * 1024 * 1024
MAX_TOTAL_QUERY_BYTES = 16 * 1024 * 1024
MAX_RECEIPT_BYTES = 32 * 1024 * 1024
# These are symbolic observation tags, not process return codes or a native ABI.
# The first two are exactly the existing scalar encoder's checked-arithmetic tags.
TRAP_TAGS = {"overflow": 1, "division_by_zero": 2, "bounds": 3,
             "allocation": 4, "user": 5}


class PrefixVerificationRejected(scalar.OptimizationRejected):
    pass


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def _digest(value):
    return sha256(_wire(value)).hexdigest()


def _fields(value, default, label):
    if type(value) is not dict:
        raise PrefixVerificationRejected(label + ": built-in dictionary required")
    try:
        items = tuple(value.items())
    except RuntimeError as error:
        raise PrefixVerificationRejected(label + ": changed during capture") from error
    if len(items) != len(default) or any(type(k) is not str for k, _ in items):
        raise PrefixVerificationRejected(label + ": exact fields required")
    result = dict(items)
    if set(result) != set(default):
        raise PrefixVerificationRejected(label + ": exact fields required")
    return result


def _limits(value):
    result = _fields(value, DEFAULT_LIMITS, "prefix limits")
    if type(result["schema"]) is not str or result["schema"] != LIMIT_SCHEMA:
        raise PrefixVerificationRejected("prefix limits: wrong schema")
    for name, minimum, maximum in (("event_limit", 0, 128),
                                    ("call_depth_limit", 1, 64)):
        if type(result[name]) is not int or not minimum <= result[name] <= maximum:
            raise PrefixVerificationRejected("prefix limits: invalid " + name)
    return {"schema": LIMIT_SCHEMA, "event_limit": result["event_limit"],
            "call_depth_limit": result["call_depth_limit"]}


def _policy(value):
    result = _fields(DEFAULT_POLICY if value is None else value,
                     DEFAULT_POLICY, "prefix policy")
    if type(result["schema"]) is not str or result["schema"] != POLICY_SCHEMA:
        raise PrefixVerificationRejected("prefix policy: wrong schema")
    if type(result["target"]) is not str or result["target"] not in scalar.TARGETS:
        raise PrefixVerificationRejected("prefix policy: unsupported target")
    for name, maximum in (("timeout_ms", 30000), ("max_scalar_operations", 65536),
                           ("max_states", 4096), ("max_obligations", 4096)):
        if type(result[name]) is not int or not 0 <= result[name] <= maximum:
            raise PrefixVerificationRejected("prefix policy: invalid " + name)
    if type(result["preconditions"]) is not list or len(result["preconditions"]) != 0:
        raise PrefixVerificationRejected("prefix policy: input assumptions are not admitted")
    return {**result, "preconditions": []}


def checker_identity():
    """Bind this source and the unchanged scalar/admission dependency inventory."""
    return {"scalar_checker_sha256": scalar.checker_identity(),
            "prefix_checker_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}


def _profile(checked):
    document = checked.as_dict()
    if checked.structured_bytes is not None or document["schema"] not in scalar.SCALAR_CFG_CORE_SCHEMAS:
        raise PrefixVerificationRejected("explicit primitive v8/v9 Core required")
    graph, types = {}, set()
    counts = {"functions": len(document["functions"]), "blocks": 0,
              "scalar_operations": 0, "call_sites": 0}
    for fn in document["functions"]:
        interface = [p["type"] for p in fn["params"]] + fn["returns"]
        if any(t not in scalar.SCALAR_CFG_TYPES for t in interface):
            raise PrefixVerificationRejected("resource-bearing function interface")
        if fn.get("return_loans", [None] * len(fn["returns"])) != [None] * len(fn["returns"]):
            raise PrefixVerificationRejected("non-null returned-loan contract")
        if set(fn["effects"]) - {"trap"}:
            raise PrefixVerificationRejected("only scalar trap effects are admitted")
        types.update(interface)
        callees = set()
        for block in fn["blocks"]:
            counts["blocks"] += 1
            local = [p["type"] for p in block["params"]]
            if block["term"]["op"] not in {"ret", "jump", "branch", "trap"}:
                raise PrefixVerificationRejected("unsupported terminator")
            for op in block["ops"]:
                local.extend(p["type"] for p in op["out"])
                if op["op"] == "call":
                    callees.add(op["attrs"]["function"])
                    counts["call_sites"] += 1
                elif op["op"] in scalar.PURE:
                    counts["scalar_operations"] += 1
                else:
                    raise PrefixVerificationRejected("unsupported operation: " + op["op"])
            if any(t not in scalar.SCALAR_CFG_TYPES for t in local):
                raise PrefixVerificationRejected("resource-bearing block or local value")
            types.update(local)
        graph[fn["name"]] = callees
    if any(c not in graph for values in graph.values() for c in values):
        raise PrefixVerificationRejected("every callee body is required")
    # No topological ordering is inferred. Cycles are executed only up to the
    # explicit observation limits in this separate relation.
    return {"core_schema": document["schema"], **counts,
            "scalar_types": sorted(types), "resource_values": 0, "returned_loans": 0,
            "call_graph": {name: sorted(graph[name]) for name in sorted(graph)}}


@dataclass(frozen=True)
class _Frame:
    function: str
    block: str
    segment: int
    environment: dict


@dataclass(frozen=True)
class _State:
    guard: object
    left: tuple
    right: tuple
    events: int
    trace: tuple = ()
    stop: str | None = None


class _Incomplete(Exception):
    def __init__(self, status, reason):
        self.status, self.reason = status, reason


class _Mismatch(Exception):
    pass


def _program(document):
    return {fn["name"]: {"definition": fn,
            "blocks": {b["id"]: b for b in fn["blocks"]},
            "segments": {b["id"]: tuple(scalar._segments(b)) for b in fn["blocks"]}}
            for fn in document["functions"]}


def _frame(program, name, values, block=None):
    block = program[name]["definition"]["entry"] if block is None else block
    parameters = program[name]["blocks"][block]["params"]
    if len(parameters) != len(values) or any(p["type"] != v[1] for p, v in zip(parameters, values)):
        raise PrefixVerificationRejected("call/edge scalar argument correspondence failed")
    return _Frame(name, block, 0, {p["name"]: value for p, value in zip(parameters, values)})


def _values(environment, names):
    return [environment[n] for n in names]


def _differences(z3, left, right):
    if len(left) != len(right) or any(a[1] != b[1] for a, b in zip(left, right)):
        raise PrefixVerificationRejected("scalar observation type/arity differs")
    return [a[0] != b[0] for a, b in zip(left, right)]


def _observation(term, barrier, encoder):
    if barrier is not None:
        return {"kind": "call", "callee": barrier["attrs"]["function"],
                "arguments": [v[0].sexpr() for v in _values(encoder.env, barrier["args"])]}
    kind = term["op"]
    if kind == "ret":
        return {"kind": "return", "values": [encoder.env[n][0].sexpr() for n in term["values"]]}
    if kind == "jump":
        return {"kind": "jump", "target": term["target"],
                "arguments": [encoder.env[n][0].sexpr() for n in term["args"]]}
    if kind == "branch":
        return {"kind": "branch", "condition": encoder.env[term["cond"]][0].sexpr(),
                **{side: {"target": term[side]["target"],
                          "arguments": [encoder.env[n][0].sexpr() for n in term[side]["args"]]}
                   for side in ("then", "else")}}
    return {"kind": "trap", "code": term["code"]}


class _Engine:
    def __init__(self, z3, context, policy, report, deadline, inputs):
        self.z3, self.context, self.policy = z3, context, policy
        self.report, self.deadline, self.inputs = report, deadline, inputs

    def clock(self):
        if time.monotonic_ns() >= self.deadline:
            raise _Incomplete("timeout", "prefix verification deadline exhausted")

    def save(self, collection, record):
        size = len(_wire(record))
        if self.report["statistics"]["evidence_bytes"] + size > MAX_TOTAL_QUERY_BYTES:
            raise _Incomplete("unknown", "complete query/observation evidence byte budget exceeded")
        self.report["statistics"]["evidence_bytes"] += size
        self.report[collection].append(record)

    def query(self, formula, kind, location, observations=None):
        self.clock()
        if len(self.report["obligations"]) >= self.policy["max_obligations"]:
            raise _Incomplete("unknown", "prefix proof-obligation budget exceeded")
        z3 = self.z3
        solver = z3.Solver(ctx=self.context)
        solver.add(formula)
        smt = solver.to_smt2()
        if len(smt.encode()) > MAX_QUERY_BYTES:
            raise _Incomplete("unknown", "symbolic query byte budget exceeded")
        remaining = (self.deadline - time.monotonic_ns()) // 1_000_000
        if remaining <= 0:
            raise _Incomplete("timeout", "prefix deadline exhausted while encoding")
        solver.set(timeout=int(remaining), random_seed=0)
        outcome = solver.check()
        row = {"id": len(self.report["obligations"]), "kind": kind,
               "location": location, "result": str(outcome),
               "smt2_sha256": sha256(smt.encode()).hexdigest(), "smt2": smt}
        if observations is not None:
            row["observations"] = observations
        if outcome == z3.unknown:
            row["reason_unknown"] = solver.reason_unknown()
        if outcome == z3.sat and kind in {"event_equivalence", "prefix_coverage"}:
            model = solver.model()
            values = []
            for name, (value, typ) in self.inputs:
                evaluated = model.eval(value, model_completion=True)
                number = (None if typ == "unit" else z3.is_true(evaluated)
                          if typ == "bool" else evaluated.as_long())
                if typ.startswith("i") and number >= 1 << (WIDTHS[typ] - 1):
                    number -= 1 << WIDTHS[typ]
                values.append({"name": name, "type": typ, "value": number})
            row["counterexample_entry_arguments"] = values
        self.save("obligations", row)
        self.clock()
        if outcome == z3.unknown:
            reason = solver.reason_unknown()
            raise _Incomplete("timeout" if "timeout" in reason.lower() else "unknown",
                              "solver did not establish the bounded relation: " + reason)
        return outcome, row["id"]

    def segment(self, frame, program):
        encoder = scalar._Encoder(self.z3, frame.environment, self.context)
        operations, call = program[frame.function]["segments"][frame.block][frame.segment]
        for operation in operations:
            self.clock()
            if self.report["statistics"]["scalar_operations_encoded"] >= self.policy["max_scalar_operations"]:
                raise _Incomplete("unknown", "prefix scalar encoding operation budget exceeded")
            self.report["statistics"]["scalar_operations_encoded"] += 1
            encoder.operation(operation)
        term = program[frame.function]["blocks"][frame.block]["term"]
        if call is None and term["op"] == "trap":
            encoder.fail(self.z3.BoolVal(True, ctx=self.context), TRAP_TAGS[term["code"]])
        return encoder, call, term

    def terminal(self, state, reachability_query):
        self.save("terminal_regions", {
            "reason": state.stop or "event_limit", "events": state.events,
            "depth": len(state.left), "guard": state.guard.sexpr(),
            "guard_sha256": sha256(state.guard.sexpr().encode()).hexdigest(),
            "reachability_query": reachability_query, "trace": list(state.trace)})


def _mismatch(z3, le, re, call, term, context):
    if call is not None:
        differences = _differences(z3, _values(le.env, call["args"]), _values(re.env, call["args"]))
    elif term["op"] == "ret":
        differences = _differences(z3, _values(le.env, term["values"]), _values(re.env, term["values"]))
    elif term["op"] == "jump":
        differences = _differences(z3, _values(le.env, term["args"]), _values(re.env, term["args"]))
    elif term["op"] == "branch":
        lc, rc = le.env[term["cond"]][0], re.env[term["cond"]][0]
        differences = [lc != rc]
        for side, condition in (("then", lc), ("else", z3.Not(lc))):
            for different in _differences(z3, _values(le.env, term[side]["args"]),
                                          _values(re.env, term[side]["args"])):
                differences.append(z3.And(condition, different))
    else:
        differences = []
    different = z3.Or(*differences) if differences else z3.BoolVal(False, ctx=context)
    return z3.Or(le.trap != re.trap, z3.And(le.trap == 0, re.trap == 0, different))


def _returned(stack, program, values):
    caller = stack[-2]
    call = program[caller.function]["segments"][caller.block][caller.segment - 1][1]
    if call is None or len(call["out"]) != len(values):
        raise PrefixVerificationRejected("invalid scalar return continuation")
    environment = dict(caller.environment)
    for output, value in zip(call["out"], values):
        if output["type"] != value[1]:
            raise PrefixVerificationRejected("scalar return continuation type differs")
        environment[output["name"]] = value
    return stack[:-2] + (_Frame(caller.function, caller.block, caller.segment, environment),)


def _explore(engine, left, right, entry, limits):
    z3, context = engine.z3, engine.context
    values = [value for _, value in engine.inputs]
    queue = deque([_State(z3.BoolVal(True, ctx=context),
                         (_frame(left, entry, values),), (_frame(right, entry, values),), 0)])
    coverage = []
    while queue:
        engine.clock()
        if engine.report["statistics"]["states_visited"] >= engine.policy["max_states"]:
            raise _Incomplete("unknown", "prefix state exploration budget exceeded")
        state = queue.popleft()
        engine.report["statistics"]["states_visited"] += 1
        lf, rf = state.left[-1], state.right[-1]
        if (lf.function, lf.block, lf.segment, len(state.left)) != (rf.function, rf.block, rf.segment, len(state.right)):
            raise PrefixVerificationRejected("paired scalar control states lost correspondence")
        location = {"function": lf.function, "block": lf.block, "segment": lf.segment,
                    "events_before": state.events, "depth": len(state.left)}
        feasible, reachable_id = engine.query(state.guard, "reachability", location)
        if feasible == z3.unsat:
            continue
        engine.report["statistics"]["max_events_reached"] = max(
            engine.report["statistics"]["max_events_reached"], state.events)
        if state.stop is not None or state.events == limits["event_limit"]:
            engine.terminal(state, reachable_id)
            coverage.append(state.guard)
            continue
        le, call, term = engine.segment(lf, left)
        re, right_call, right_term = engine.segment(rf, right)
        if call != right_call or term != right_term:
            raise PrefixVerificationRejected("exact call/terminator skeleton differs")
        observations = {"base": {"first_trap_tag": le.trap.sexpr(),
                                   "nontrapping_event": _observation(term, call, le)},
                        "candidate": {"first_trap_tag": re.trap.sexpr(),
                                       "nontrapping_event": _observation(term, call, re)}}
        outcome, query_id = engine.query(z3.And(state.guard, _mismatch(z3, le, re, call, term, context)),
                                         "event_equivalence", location, observations)
        if outcome == z3.sat:
            engine.report["counterexample_event"] = {**location, "query": query_id,
                                                       "preceding_trace": list(state.trace)}
            raise _Mismatch()
        count = state.events + 1
        common = {**location, "query": query_id}
        # A scalar failure aborts before the pending call/terminator. No
        # continuation, fabricated cleanup or later failure is observed.
        queue.append(_State(z3.And(state.guard, le.trap != 0), state.left, state.right,
                            count, state.trace + ({**common, "kind": "trap"},), "first_trap"))
        normal = z3.And(state.guard, le.trap == 0)
        if call is not None:
            trace = state.trace + ({**common, "kind": "call", "callee": call["attrs"]["function"]},)
            if len(state.left) == limits["call_depth_limit"]:
                queue.append(_State(normal, state.left, state.right, count, trace, "call_depth_limit"))
            else:
                name = call["attrs"]["function"]
                ls = state.left[:-1] + (_Frame(lf.function, lf.block, lf.segment + 1, le.env),
                                       _frame(left, name, _values(le.env, call["args"])))
                rs = state.right[:-1] + (_Frame(rf.function, rf.block, rf.segment + 1, re.env),
                                        _frame(right, name, _values(re.env, call["args"])))
                queue.append(_State(normal, ls, rs, count, trace))
        elif term["op"] == "ret":
            trace = state.trace + ({**common, "kind": "return"},)
            if len(state.left) == 1:
                queue.append(_State(normal, state.left, state.right, count, trace, "returned"))
            else:
                queue.append(_State(normal,
                    _returned(state.left, left, _values(le.env, term["values"])),
                    _returned(state.right, right, _values(re.env, term["values"])), count, trace))
        elif term["op"] == "jump":
            trace = state.trace + ({**common, "kind": "jump", "target": term["target"]},)
            queue.append(_State(normal,
                state.left[:-1] + (_frame(left, lf.function, _values(le.env, term["args"]), term["target"]),),
                state.right[:-1] + (_frame(right, rf.function, _values(re.env, term["args"]), term["target"]),),
                count, trace))
        elif term["op"] == "branch":
            condition = le.env[term["cond"]][0]
            for side, guard in (("then", condition), ("else", z3.Not(condition))):
                edge = term[side]
                trace = state.trace + ({**common, "kind": "branch", "selected": side,
                                       "target": edge["target"]},)
                queue.append(_State(z3.And(normal, guard),
                    state.left[:-1] + (_frame(left, lf.function, _values(le.env, edge["args"]), edge["target"]),),
                    state.right[:-1] + (_frame(right, rf.function, _values(re.env, edge["args"]), edge["target"]),),
                    count, trace))
        # An explicit trap has no normal successor. Its tag was installed
        # after all scalar operations, so it cannot replace an earlier trap.
    union = z3.Or(*coverage) if coverage else z3.BoolVal(False, ctx=context)
    outcome, query_id = engine.query(z3.Not(union), "prefix_coverage", {"entry": entry})
    engine.report["coverage_query"] = query_id
    if outcome != z3.unsat:
        raise _Incomplete("unknown", "reachable input domain is not covered by complete terminal prefixes")


def verify_scalar_recursive_prefix(base, candidate, *, entry, prefix_limits, policy=None):
    """Check the selected entry's finite semantic-event prefixes for all inputs.

    Semantic limits are mandatory. Event zero stops before any operation;
    depth includes the initial frame. A call is observed before a depth stop.
    Return/trap/depth stops on the last allowed event take precedence over an
    event-limit stop. Solver/state/encoding limits never count as semantic stops.
    No result from this function authorizes native construction or adoption.
    """
    started = time.monotonic_ns()
    limits, policy = _limits(prefix_limits), _policy(policy)
    deadline = started + policy["timeout_ms"] * 1_000_000
    if type(entry) is not str or not 1 <= len(entry) <= 128:
        raise PrefixVerificationRejected("an exact bounded nonempty entry name is required")
    identity = checker_identity()
    report = {
        "schema": SCHEMA, "profile": PROFILE, "status": "unknown", "entry": entry,
        "verification_digest_scope": {
            "encoding": "UTF-8 JSON; sorted keys; compact separators; no NaN",
            "excluded_fields": ["elapsed_ns", "verification_sha256"],
            "elapsed_ns": "non-semantic observation through complete evidence sealing",
        },
        "prefix_limits": limits, "prefix_limits_sha256": _digest(limits),
        "policy": policy, "policy_sha256": _digest(policy), "checker": identity,
        "preconditions": [], "obligations": [], "terminal_regions": [],
        "statistics": {"states_visited": 0, "scalar_operations_encoded": 0,
                       "max_events_reached": 0, "evidence_bytes": 0},
        "semantics": {
            "events": ["call", "return", "jump", "branch", "first_trap"],
            "integer_widths": dict(sorted(WIDTHS.items())),
            "unit_value": None, "checked_overflow": "first overflow trap",
            "wrapping_arithmetic": "modulo 2**declared_width",
            "signed_division": "truncate toward zero; zero trap before MIN/-1 overflow",
            "first_trap_tags": dict(TRAP_TAGS),
            "trap_location_and_instruction_count_observed": False,
            "branch_arguments": "only the selected edge; simultaneous parameter assignment",
            "call_returns": "actual callee execution and explicit saved caller continuation",
            "event_cutoff": "before the next scalar segment, after exactly event_limit events",
            "depth_cutoff": "after equal call arguments are observed, before exceeding call_depth_limit frames",
            "terminal_stop_precedence": ["first_trap", "returned", "call_depth_limit", "event_limit"],
            "computational_budget_is_semantic_cutoff": False,
        },
        "encoding_limits": {"query_bytes": MAX_QUERY_BYTES,
                            "total_evidence_bytes": MAX_TOTAL_QUERY_BYTES,
                            "receipt_bytes": MAX_RECEIPT_BYTES},
        "backend_relation": {
            "target": policy["target"], "pointer_width": 64,
            "existing_scalar_encoder": "hepta.hia_optimization._Encoder",
            "existing_dag_relation": scalar.SCALAR_CFG_PROFILE,
            "existing_dag_admission_changed": False,
            "llvm_or_direct_builder_invoked": False,
            "recursive_native_refinement_established": False,
        },
        "claims": {
            "finite_prefix_equivalence_checked": False,
            "all_scalar_inputs_in_declared_widths": False,
            "complete_reachable_prefix_domain_checked": False,
            "whole_program_equivalence_proved": False,
            "unbounded_equivalence_proved": False, "termination_proved": False,
            "vm_tick_budget_stop_preserved": False, "resource_rewrites_proved": False,
            "returned_loan_optimization_proved": False,
            "backend_refinement_proved": False, "recursive_native_refinement_proved": False,
            "native_execution_qualified": False, "artifact_adoption_authority": False,
            "deployment_authority": False, "whole_language_soundness_proved": False,
        },
    }

    def seal():
        # The observation time is outside the evidence digest, so its final
        # sample can include the complete serialization and hashing work.
        evidence = {k: v for k, v in report.items()
                    if k not in {"elapsed_ns", "verification_sha256"}}
        report["verification_sha256"] = _digest(evidence)
        # Reserve the largest permitted elapsed encoding before the final
        # clock sample. Replacing it with the actual value cannot grow the
        # complete receipt; no large serialization remains after that sample.
        if len(_wire({**report, "elapsed_ns": (1 << 64) - 1})) > MAX_RECEIPT_BYTES:
            raise PrefixVerificationRejected("complete prefix receipt exceeds its bounded encoding")
        finished = time.monotonic_ns()
        elapsed = finished - started
        if type(elapsed) is not int or not 0 <= elapsed < (1 << 64):
            raise PrefixVerificationRejected("invalid monotonic elapsed observation")
        report["elapsed_ns"] = elapsed
        return finished

    def finish(status, reason):
        report.update(status=status, reason=reason)
        finished = seal()
        if status == "prefix_verified" and finished >= deadline:
            report.update(status="timeout", reason="prefix verification deadline exhausted during evidence sealing")
            report["claims"].update(finite_prefix_equivalence_checked=False,
                                    all_scalar_inputs_in_declared_widths=False,
                                    complete_reachable_prefix_domain_checked=False)
            seal()
        return report

    try:
        original, revised = verify_program(base), verify_program(candidate)
    except (HIAProgramRejected, ValueError) as error:
        return finish("rejected", "Core admission failed: " + str(error))
    report.update(base_sha256=original.sha256, candidate_sha256=revised.sha256,
                  base_input_sha256=original.input_sha256, candidate_input_sha256=revised.input_sha256)
    try:
        profiles = [_profile(p) for p in (original, revised)]
    except PrefixVerificationRejected as error:
        return finish("unknown", str(error))
    report["core_profile_selection"] = {"base": profiles[0], "candidate": profiles[1]}
    if profiles[0]["core_schema"] != profiles[1]["core_schema"]:
        return finish("unknown", "cross-schema bounded equivalence is outside this relation")
    if entry not in original.scalar_entrypoints or entry not in revised.scalar_entrypoints:
        return finish("unknown", "selected entry is not a public scalar entry in both programs")
    ld, rd = original.as_dict(), revised.as_dict()
    if scalar._skeleton(ld) != scalar._skeleton(rd):
        return finish("unknown", "function, CFG, call or terminator interfaces differ")
    if sum(p["scalar_operations"] for p in profiles) > policy["max_scalar_operations"]:
        return finish("unknown", "static scalar verification operation budget exceeded")
    if policy["timeout_ms"] == 0:
        return finish("timeout", "prefix verification deadline exhausted before solving")
    try:
        import z3
    except ImportError:
        return finish("unknown", "optional pinned z3-solver is unavailable")
    if z3.get_version_string() != scalar.PINNED_Z3_VERSION:
        return finish("unknown", "SMT solver version differs from the qualified scalar profile")
    try:
        report["solver"] = scalar._solver_identity(z3)
    except scalar.OptimizationRejected as error:
        return finish("unknown", str(error))
    context = z3.Context()
    left, right = _program(ld), _program(rd)
    parameters = left[entry]["definition"]["params"]
    inputs = [(p["name"], scalar._fresh(z3, "prefix.input:" + str(index), p["type"], context))
              for index, p in enumerate(parameters)]
    engine = _Engine(z3, context, policy, report, deadline, inputs)
    try:
        _explore(engine, left, right, entry, limits)
        if checker_identity() != identity:
            return finish("unknown", "prefix/scalar checker source changed during verification")
        if scalar._solver_identity(z3) != report["solver"]:
            return finish("unknown", "SMT implementation changed during verification")
        engine.clock()
    except _Mismatch:
        return finish("rejected", "a reached event/first-trap counterexample exists within the explicit prefix")
    except _Incomplete as error:
        return finish(error.status, error.reason)
    except (KeyError, IndexError, scalar.OptimizationRejected, z3.Z3Exception) as error:
        return finish("unknown", "bounded symbolic correspondence unavailable: " + str(error))
    report["claims"].update(finite_prefix_equivalence_checked=True,
                            all_scalar_inputs_in_declared_widths=True,
                            complete_reachable_prefix_domain_checked=True)
    return finish("prefix_verified", "all reached event mismatches and uncovered-input queries are UNSAT within the stated limits")


def _plain_receipt(value, depth=0, budget=None):
    """Detach only exact JSON built-ins; reject equality/iteration impostors."""
    budget = [0] if budget is None else budget
    budget[0] += 1
    if budget[0] > 262144:
        raise PrefixVerificationRejected("prefix receipt node limit exceeded")
    if depth > 64:
        raise PrefixVerificationRejected("prefix receipt nesting limit exceeded")
    if type(value) is str and len(value.encode()) > MAX_RECEIPT_BYTES:
        raise PrefixVerificationRejected("prefix receipt string byte limit exceeded")
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is list:
        return [_plain_receipt(x, depth + 1, budget) for x in tuple(value)]
    if type(value) is dict:
        items = tuple(value.items())
        if any(type(k) is not str for k, _ in items):
            raise PrefixVerificationRejected("prefix receipt keys must be built-in strings")
        return {k: _plain_receipt(x, depth + 1, budget) for k, x in items}
    raise PrefixVerificationRejected("prefix receipt requires exact JSON built-ins")


def recheck_scalar_recursive_prefix(receipt, base, candidate, *, entry, prefix_limits, policy=None):
    """Freshly replay a prefix receipt, without granting artifact authority.

    The receipt digest alone grants nothing. Actual inputs, limits, policy,
    source and solver identities, complete queries and terminal coverage must
    agree with a new successful execution. Elapsed wall time is a strictly
    validated observation, excluded from the evidence digest and comparison.
    """
    if type(receipt) is not dict:
        raise PrefixVerificationRejected("a built-in prefix receipt dictionary is required")
    detached = _plain_receipt(receipt)
    if len(_wire(detached)) > MAX_RECEIPT_BYTES:
        raise PrefixVerificationRejected("prefix receipt byte limit exceeded")
    digest = detached.pop("verification_sha256", None)
    evidence = {k: v for k, v in detached.items() if k != "elapsed_ns"}
    if type(digest) is not str or digest != _digest(evidence):
        raise PrefixVerificationRejected("prefix receipt complete evidence digest differs")
    if detached.get("schema") != SCHEMA or detached.get("profile") != PROFILE or detached.get("status") != "prefix_verified":
        raise PrefixVerificationRejected("only this exact prefix relation can be rechecked")
    limits, checked_policy = _limits(prefix_limits), _policy(policy)
    elapsed = detached.get("elapsed_ns")
    if type(elapsed) is not int or not 0 <= elapsed < checked_policy["timeout_ms"] * 1_000_000:
        raise PrefixVerificationRejected("successful prefix elapsed observation is invalid or exceeds its deadline")
    if detached.get("entry") != entry or detached.get("prefix_limits") != limits or detached.get("policy") != checked_policy:
        raise PrefixVerificationRejected("prefix receipt entry, semantic limits or policy differ")
    fresh = verify_scalar_recursive_prefix(base, candidate, entry=entry,
                                           prefix_limits=limits, policy=checked_policy)
    if fresh["status"] != "prefix_verified":
        raise PrefixVerificationRejected("fresh prefix relation is not established: " + fresh["status"])
    stable = {k: v for k, v in fresh.items() if k not in {"elapsed_ns", "verification_sha256"}}
    old = {k: v for k, v in detached.items() if k != "elapsed_ns"}
    if _wire(stable) != _wire(old):
        raise PrefixVerificationRejected("prefix receipt does not match fresh complete evidence")
    return fresh
