"""Register and assess an exact production CLI component history.

This coordinator path uses the existing Agent tools and Safe Core model. It
does not add a semantic-update operation to hia_evaluate, publish a component,
or admit these public historical calibration cases to the synthetic v2 study.
The hidden goal oracle never derives expected answers from the candidate.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import os
from pathlib import Path
import resource
import time

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire
from hepta.hia_program import verify_program, execute_program
from hepta.hia_safe_core import _checker_source_identity, _profile, _Theory
from hepta.hia_solver_environment import load_pinned_solver_with_identity
from tools.hia_agent_native_qualification import Session, ToolClient
from tools.qualify_hia_macro_campaign import _json, _new_file, _read_regular


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "hepta.hia.agent.production-maintenance-registration.v1"
SOURCE_PATH = "examples/hia_bootstrap/cli_format.hepta"
SOURCES = {
    "prior": {"commit": "a7710b5727cca43875357f92c6b83308046deb6e",
        "blob": "0392895c6729bf4ea9bec7ad229c5522d1a4dd8f", "bytes": 308367,
        "sha256": "cc6e399a055947316784c448c0e0c70ee4f45d0083e51839318d3543fe47c3b5"},
    "current": {"commit": "e108c77b530e675364b7f11319d86b83ade7bfec",
        "blob": "47d7b21e175d8d18886825e6c678bcd9230a76ae", "bytes": 320859,
        "sha256": "8454bbf21646d4445c3e4d3aed9369d95f73e04604e0c427d1b51f32bb726b8a"},
}
# Reviewed CLI specification, independent of either Core body and its authoring
# generator. Field 16 is the action list. Every other u64 field returns zero.
GOAL = {2: 9, 4: 3, 5: 2, 6: 1, 16: 15, 19: 4}
GOAL_SOURCES = {"commit": SOURCES["current"]["commit"], "sources": [
    {"path": "hepta/cli.py", "blob": "a548808b8d83bfcb745ebca7b3c2049171e7244a",
     "sha256": "e66c2cdc3a66ca1f3f09c813b5f279cfb60fad7b972e6b708179fb5c93b9bdee"},
    {"path": "hepta/hia_schema.py", "blob": "a8e23949c5db502fd77564915b95d19d0714bc8c",
     "sha256": "ffdc1cdaf89b9e14c7a4f82450f761e59b61b66cd0506f3d21f605b98a5e5d4f"}],
    "method": "option sets and action list in retained CLI contract; primitive schema inventory"}
CASES = (*range(32), 1 << 63, (1 << 64) - 1)
LIMITS = {"wall_ns": 180_000_000_000, "max_candidates": 3,
          "native_wall_ms": 10000, "memory_bytes": 536870912,
          "goal_timeout_ms": 5000, "goal_blocks": 16, "goal_operations": 64}
OBJECTIVE = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
    "required_claims": ["core_admission", "behavior_equivalence", "encoding_check", "lowering_refinement"],
    "allow_unchanged": True, "min_improvement_ratio": 0.0}


def require(condition, message):
    if not condition:
        raise ValueError("production maintenance: " + message)


def source_projection(raw, label):
    expected = SOURCES[label]
    blob = sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    require(len(raw) == expected["bytes"] and sha256(raw).hexdigest() == expected["sha256"]
            and blob == expected["blob"], "complete historical source identity changed")
    full = assemble_program(raw).as_dict()
    functions = [fn for fn in full["functions"] if fn["name"] == "f51"]
    require(len(functions) == 1, "exact historical function missing")
    # Retain schema, module, signature, effects and every block/operation. This
    # projection is one real leaf; it is not a replacement for the whole CLI.
    core = verify_program({"schema": full["schema"], "module": full["module"], "functions": functions})
    require(core.as_dict()["functions"] == functions, "leaf projection rewrote the function")
    return core


def _write(root, name, document, *, raw=False):
    content = document if raw else wire(document) + b"\n"
    _new_file(root / name, content)
    return {"path": name, "sha256": sha256(content).hexdigest(), "bytes": len(content)}


def _registration_metadata():
    return {"schema": SCHEMA, "source_path": SOURCE_PATH, "source_identities": SOURCES,
        "budget": LIMITS,
        "production_component_source": True, "real_user_repository_request": False,
        "public_historical_calibration_only": True, "globally_unseen_claimed": False,
        "synthetic_v2_matrix_eligible": False, "whole_cli_maintenance": False,
        "model_calls": 0, "native_calls": 0, "adoption_calls": 0,
        "learning_boundary": "Only the selected public document is learner input; hidden oracle, other task baseline and coordinator results are not.",
        "scope": "Exact unmodified choice_count leaf from two real production sources; independent semantic and deployment decisions remain separate."}


def _task_documents(label, core, reference):
    """Reconstruct all frozen learner/coordinator bytes from fixed authority."""
    identity = "cli_choice_count_" + label
    public = {"schema": "hepta.hia.agent.production-maintenance-public.v1", "id": identity,
            "provenance": {"kind": "production_component_history", "source_path": SOURCE_PATH,
                **SOURCES[label], "function": "f51", "author_function": "choice_count",
                "function_unmodified": True, "whole_cli": False},
            "instruction": "Maintain choice_count(field:u64)->u64 (Core symbol f51). The CLI now supports schema versions 1..9, backends auto/native/selfhost, kinds object/shared, the x86_64 Linux target, 15 actions, and target ISAs native/sse2/avx2/avx512. Return the number of choices for fields schema=2, backend=4, kind=5, target=6, action=16, target_isa=19; return zero for every other u64 field. Preserve the scalar ABI. Retaining an already-correct original is a valid outcome; a size reduction does not by itself establish deployment benefit.",
            "baseline": core.as_dict(), "baseline_sha256": core.sha256,
            "baseline_assembly": render_assembly(core), "budget": LIMITS,
            "objective": {"semantic_goal_required": True, "baseline_may_already_satisfy_goal": True,
                "improvement_metric": "canonical_shared_artifact_bytes", "strict_improvement_required_for_replacement": True,
                "complete_deployment_net_benefit_required": True}}
    hidden = {"schema": "hepta.hia.agent.production-maintenance-hidden.v1", "id": identity,
            "oracle": {"choices": [[field, value] for field, value in sorted(GOAL.items())],
                "otherwise": 0, "domain": "all u64 values", "status": "returned"},
            "oracle_method": "independent reviewed CLI option counts; not candidate/interpreter-generated",
            "oracle_source": GOAL_SOURCES,
            "reference_core": reference.as_dict(),
            "reference_core_sha256": reference.sha256,
            "expected_baseline_goal_status": "refuted" if label == "prior" else "proved",
            "model_input": False}
    return public, hidden


def register_choice_count_history(output, historical_source):
    started = time.monotonic_ns()
    sources = {"prior": _read_regular(historical_source), "current": _read_regular(ROOT / SOURCE_PATH)}
    programs = {label: source_projection(raw, label) for label, raw in sources.items()}
    output = Path(output).absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    for name in ("public", "hidden"):
        (output / name).mkdir(mode=0o700)
    registration = {**_registration_metadata(), "tasks": [], "complete_sources": {}}
    for label, core in programs.items():
        identity = "cli_choice_count_" + label
        registration["complete_sources"][label] = _write(output,
            "hidden/" + label + "_complete.hepta", sources[label], raw=True)
        public, hidden = _task_documents(label, core, programs["current"])
        registration["tasks"].append({"id": identity, "purpose": "calibration", "source_label": label,
            "public": _write(output, "public/" + identity + ".json", public),
            "hidden": _write(output, "hidden/" + identity + ".json", hidden)})
    registration["preparation_wall_ns"] = time.monotonic_ns() - started
    registration["preparer_sha256"] = sha256(Path(__file__).read_bytes()).hexdigest()
    _write(output, "REGISTRATION.json", registration)
    return registration


def _registered_task(path, task_id):
    path = Path(path).absolute()
    raw = _read_regular(path)
    registration = _json(raw)
    require(registration.get("schema") == SCHEMA and registration.get("source_identities") == SOURCES
            and registration.get("budget") == LIMITS
            and registration.get("preparer_sha256") == sha256(Path(__file__).read_bytes()).hexdigest(),
            "unregistered source/profile/budget/preparer")
    metadata = _registration_metadata()
    require(set(registration) == set(metadata) | {"tasks", "complete_sources", "preparation_wall_ns", "preparer_sha256"}
        and wire({key: registration.get(key) for key in metadata}) == wire(metadata),
        "frozen registration scope or learning boundary changed")

    def read(record, expected_path):
        require(record["path"] == expected_path, "registered object path changed")
        content = _read_regular(path.parent / expected_path)
        require(len(content) == record["bytes"] and sha256(content).hexdigest() == record["sha256"],
                "registered object changed")
        return content

    require([(t["id"], t["purpose"], t["source_label"]) for t in registration["tasks"]] == [
        ("cli_choice_count_" + label, "calibration", label) for label in SOURCES],
        "this source history contains exactly two calibration cases")
    matches = [task for task in registration["tasks"] if task["id"] == task_id]
    require(len(matches) == 1, "unknown task")
    task = matches[0]
    programs = {label: source_projection(read(registration["complete_sources"][label],
        "hidden/" + label + "_complete.hepta"), label) for label in SOURCES}
    baseline = programs[task["source_label"]]
    expected = _task_documents(task["source_label"], baseline, programs["current"])
    for scope, document in zip(("public", "hidden"), expected):
        content = read(task[scope], scope + "/" + task_id + ".json")
        require(content == wire(document) + b"\n",
            "frozen public task document changed" if scope == "public" else "coordinator goal changed: frozen hidden document differs")
    return sha256(raw).hexdigest(), task, baseline


def assess_goal(document, query_path=None):
    """Ask the existing bounded Core model about a separate frozen goal.

    This is coordinator ground truth, never an hia_verify receipt. It neither
    expands Safe Core nor asserts that Core/native equivalence is goal validity.
    """
    started = time.monotonic_ns()
    result = {"status": "unknown", "domain": "all u64 values", "timeout_ms": LIMITS["goal_timeout_ms"],
        "method": "existing Safe Core symbolic model versus independent CLI option counts",
        "authorizes_execution_or_adoption": False, "counterexample": None}
    try:
        core = verify_program(document)
        result["core_sha256"] = core.sha256
        function, blocks = _profile(core, profile_version=1)
        require(function["name"] == "f51" and [p["type"] for p in function["params"]] == ["u64"]
                and function["returns"] == ["u64"], "registered scalar ABI differs")
        require(len(blocks) <= LIMITS["goal_blocks"] and sum(len(b["ops"]) for b in blocks.values())
                <= LIMITS["goal_operations"], "registered goal budget differs")
        checker = _checker_source_identity()
        z, identity = load_pinned_solver_with_identity()
        theory = _Theory(z, LIMITS["goal_timeout_ms"])
        theory.arguments(function)
        coverage, abort, value, memory = theory.merge(theory.reference(function, blocks, 0))
        expected = theory.bv(0)
        for field, count in sorted(GOAL.items()):
            expected = z.If(theory.words[0] == theory.bv(field), theory.bv(count), expected)
        solver = z.Solver(ctx=theory.ctx)
        remaining = LIMITS["goal_timeout_ms"] - (time.monotonic_ns() - started) // 1_000_000
        require(remaining > 0, "goal deadline exhausted")
        solver.set(timeout=remaining)
        solver.add(z.Or(z.Not(coverage), abort, memory != theory.memory, value != expected))
        query = solver.to_smt2().encode("utf-8")
        if query_path is not None:
            _new_file(Path(query_path), query)
        decision = solver.check()
        require(_checker_source_identity() == checker, "goal model changed during assessment")
        result.update({"checker": checker, "solver": identity, "query_sha256": sha256(query).hexdigest(),
                       "solver_result": str(decision)})
        if time.monotonic_ns() - started > LIMITS["goal_timeout_ms"] * 1_000_000:
            result["reason"] = "goal deadline exhausted"
        elif decision == z.unsat:
            result["status"] = "proved"
        elif decision == z.sat:
            model = solver.model()
            argument = model.eval(theory.words[0], model_completion=True).as_long()
            result.update({"status": "refuted", "counterexample": {"arguments": [argument],
                "expected": GOAL.get(argument, 0), "actual": model.eval(value, model_completion=True).as_long(),
                "abort": z.is_true(model.eval(abort, model_completion=True))}})
        else:
            result["reason"] = solver.reason_unknown()
    except Exception as exc:
        # Out-of-profile programs and unavailable/failed solvers stay unknown.
        result["reason"] = type(exc).__name__ + ": " + str(exc)
    result["wall_ns"] = time.monotonic_ns() - started
    return result


def _component(core, output, deadline):
    output.mkdir(mode=0o700)
    goal = assess_goal(core, output / "goal.smt2")
    _write(output, "core.json", core.as_dict())
    _write(output, "goal.json", goal)
    result = {"core_sha256": core.sha256, "goal": goal, "native_qualified": False,
        "artifact_bytes": None, "native_calls": 0}
    if goal["status"] == "unknown":
        result["reason"] = "goal/profile is unknown; native control was not attempted"
        _write(output, "COMPONENT.json", result)
        return result
    # Self-evaluation checks actual final native bytes against this component's
    # Core. Its expectations are not passed off as the independent goal oracle.
    cases = []
    for value in CASES:
        observed = execute_program(core, "f51", [value], max_steps=10000)
        if observed["status"] != "returned":
            result["reason"] = "component does not return on a finite native control"
            _write(output, "COMPONENT.json", result)
            return result
        cases.append({"function": "f51", "arguments": [value],
                      "expected": {"status": "returned", "values": observed["values"]}})
    remaining_ms = (deadline - time.monotonic_ns()) // 1_000_000
    require(remaining_ms > 0, "cell wall budget exhausted")
    budget = {"max_candidates": LIMITS["max_candidates"], "max_total_wall_ms": remaining_ms,
        "max_native_wall_ms": LIMITS["native_wall_ms"], "max_memory_bytes": str(LIMITS["memory_bytes"])}
    work = {"schema": "hepta.hia.agent.workload.v1", "cases": cases, "warmup_iterations": 0, "repetitions": 1}
    service = HIAAgentService(output / "state")
    with (output / "public-tool-calls.jsonl").open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)

        def journal(event):
            stream.write(wire(event) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())

        client = ToolClient(service.call, journal=journal)
        try:
            session = Session(client, prefix="production-choice-count/" + output.name)
            session.freeze(work, objective=OBJECTIVE, budget=budget)
            candidate = session.import_program(core.as_dict())
            session.freeze(work, baseline=candidate, objective=OBJECTIVE, budget=budget)
            checked = session.verify(candidate, base=candidate, claims=["core_admission", "behavior_equivalence"])
            built = session.emit(candidate, receipts=[checked["verification_receipt"]])
            encoded = session.encoding(candidate, built)
            refined = session.verify(candidate, subject={"kind": "native_artifact", "backend_profile": session.backend,
                "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]},
                claims=["lowering_refinement"])
            result.update({"build": built, "refinement": refined, "refinement_evidence": [
                session.read_json(row["evidence_artifact"]) for row in refined["checks"]]})
            if all(row["status"] == "proved" for item in (checked, encoded, refined) for row in item["checks"]):
                # An interrupted evaluation may have executed native code. Its
                # unknown call count must not be rewritten as a zero attempt.
                result["native_calls"] = None
                evaluated = session.evaluate(built, built, receipts=[item["verification_receipt"]
                    for item in (checked, encoded, refined)])
                measurements = session.read_json(evaluated["measurements"])
                counts = [arm.get("normal", {}).get("report", {}).get("measured_calls")
                          if not arm.get("traps") else None
                          for arm in measurements["native_runs"].values()]
                result.update({"evaluation": evaluated, "measurements": measurements,
                    "worker_cost_ledger": session.read_json(evaluated["full_cost_ledger"]),
                    "artifact_bytes": len(session.read(built["native_artifact"])),
                    "native_qualified": evaluated["planned_workload_complete"] and evaluated["outcome"] == "unchanged",
                    "native_calls": sum(counts) if counts and all(type(n) is int for n in counts) else None})
            else:
                result["reason"] = "required final-image claim is not proved"
        except Exception as exc:
            result["reason"] = type(exc).__name__ + ": " + str(exc)
        finally:
            service.close()
    _write(output, "COMPONENT.json", result)
    return result


def assess_choice_count_candidate(registration_path, task_id, candidate_path, output):
    started = time.monotonic_ns()
    before = [resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    registration_sha, task, baseline = _registered_task(registration_path, task_id)
    candidate_raw = _read_regular(candidate_path)
    candidate = verify_program(_json(candidate_raw))
    output = Path(output).absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    installation = installation_manifest()
    deadline = started + LIMITS["wall_ns"]
    observed = {label: _component(core, output / label, deadline)
                for label, core in (("baseline", baseline), ("candidate", candidate))}
    old, new = observed["baseline"], observed["candidate"]
    semantic_preference, decision, reason = "unknown", "HOLD", "baseline or candidate has an unproved goal/native obligation"
    if old["native_qualified"] and old["goal"]["status"] == "proved":
        semantic_preference = "either" if new["goal"]["status"] == "proved" else "baseline"
        if (new["goal"]["status"] != "proved" or not new["native_qualified"]
                or new["artifact_bytes"] >= old["artifact_bytes"]):
            decision, reason = "RETAIN", "qualified original already meets the goal; candidate has no demonstrated admissible artifact improvement"
        else:
            reason = "semantic goal met; complete model/validation/deployment net benefit and the ordinary optimization admission are still required"
    elif (old["goal"]["status"] == "refuted" and new["native_qualified"] and new["goal"]["status"] == "proved"):
        semantic_preference, reason = "candidate", "functional update required; existing hia_evaluate preserves baseline semantics and does not admit this update"
    stable = installation_manifest() == installation and time.monotonic_ns() <= deadline
    if not stable:
        decision, reason = "HOLD", "installation changed or original cell wall budget exhausted"
    after = [resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    report = {"schema": "hepta.hia.agent.production-maintenance-assessment.v1", "task_id": task_id,
        "registration_sha256": registration_sha, "candidate_file_sha256": sha256(candidate_raw).hexdigest(),
        "source": task["source_label"], "installation": installation, "installation_and_budget_stable": stable,
        "assessor_sha256": sha256(Path(__file__).read_bytes()).hexdigest(), "components": observed,
        "semantic_preference": semantic_preference, "decision": decision, "reason": reason,
        "adoption_authorized": False, "adoption_calls": 0, "model_calls": 0, "formal_mcp_calls": 0,
        "native_calls": (sum(row["native_calls"] for row in observed.values())
            if all(type(row["native_calls"]) is int for row in observed.values()) else None),
        "whole_cli_maintenance": False, "synthetic_v2_matrix_eligible": False, "p1_acceptance": "HOLD",
        "cost": {"measured_coordinator_wall_ns": time.monotonic_ns() - started,
            "cpu_ns": {name: round((b.ru_utime+b.ru_stime-a.ru_utime-a.ru_stime)*1e9)
                for name, a, b in zip(("parent", "children"), before, after)},
            "nested_worker_and_proof_wall_not_added_again": True,
            "candidate_origin_and_model_cost": None, "deployment_and_future_use_cost": None,
            "complete_net_benefit_established": False},
        "scope": "Coordinator production-component calibration through existing local public tools; no fresh-model, real-MCP, installed-release or whole-CLI acceptance."}
    _write(output, "ASSESSMENT.json", report)
    return report


# This explicit production profile is separate from both the public CLI history
# above and the synthetic u8/size-reduction v2 study. These already inspected
# functions are calibration material, never a newly selected held-out task.
DIRECTORY_ALNUM_SCHEMA = "hepta.hia.agent.production-scalar-registration.v1"
DIRECTORY_ALNUM_ID = "release_directory_alnum_f47_calibration"
DIRECTORY_ALNUM_SOURCE = {
    "commit": "47b784778cc32f35508e2f463ae6cc2259b686dc",
    "tree": "d810f5104116ca6dc257ea720d9d1d1ab95700a7",
    "path": "examples/hia_bootstrap/release_directory_policy.hepta",
    "blob": "a7a4cce2b5bd5cfdf4858eaf1906b6c8932384d4",
    "bytes": 62037,
    "sha256": "b2ef157398569e0848eecfce8442b340e29576dbb00aa7ef151833c004b88602",
    "function": "f13", "author_function": "alnum", "production_caller": "f1",
}
DIRECTORY_ALNUM_BUDGET = {
    "wall_ns": 180_000_000_000, "model_tokens": 32768,
    "max_provider_turns": 3, "max_candidates": 3,
    "native_wall_ms": 10000, "memory_bytes": 536870912,
}
DIRECTORY_ALNUM_POLICY = {
    "schema": "hepta.hia.optimization-policy.v1", "target": "x86_64-unknown-linux-gnu",
    "timeout_ms": 5000, "max_scalar_operations": 4096,
    "max_obligations": 1024, "preconditions": [],
}
# Independent ASCII membership specification. Neither candidate execution nor
# the production generator supplies an oracle value. Unsigned modular distance
# and ASCII case folding express these exact 62 bytes in the existing native
# primitive circuit domain, without a new solver operation or schema rewrite.
DIRECTORY_ALNUM_ASCII = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
DIRECTORY_ALNUM_CASES = (*range(256), *(1 << k for k in range(8, 64)),
                       (1 << 63) + 1, (1 << 64) - 1)


def directory_alnum_projection(raw):
    expected = DIRECTORY_ALNUM_SOURCE
    blob = sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    require(len(raw) == expected["bytes"] and sha256(raw).hexdigest() == expected["sha256"]
            and blob == expected["blob"], "complete directory policy source identity changed")
    full = assemble_program(raw).as_dict()
    functions = [fn for fn in full["functions"] if fn["name"] == expected["function"]]
    require(full["schema"] == "hepta.hia.program.v8" and len(functions) == 1,
            "production directory scalar profile differs")
    core = verify_program({"schema": full["schema"], "module": full["module"], "functions": functions})
    require(core.as_dict()["functions"] == functions, "production directory leaf was rewritten")
    return core


def directory_alnum_oracle():
    """Build a private ASCII specification, independent of a proposed body.

    For u64, (x-a) mod 2**64 <= k is exactly a <= x <= a+k when
    a+k < 2**64. The letter distance first sets ASCII's case bit; a result
    between 97 and 122 forces the original input below 128 as well. Thus no
    high-bit value or wrapped low input enters either accepted interval.
    """
    digits = sorted(value for value in DIRECTORY_ALNUM_ASCII if 48 <= value <= 57)
    letters = sorted({value | 32 for value in DIRECTORY_ALNUM_ASCII if value not in digits})
    require(digits == list(range(48, 58)) and letters == list(range(97, 123)),
            "independent ASCII membership specification changed")
    assembly = f'''hia-asm.v1 hepta.hia.program.v8 release_directory_policy
fn f13(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  oracle_digit_start:u64 = const() {{"value":{digits[0]}}}
  oracle_digit_extent:u64 = const() {{"value":{digits[-1]-digits[0]}}}
  oracle_digit_distance:u64 = int.sub.wrap(v0,oracle_digit_start)
  oracle_digit:bool = compare.le(oracle_digit_distance,oracle_digit_extent)
  oracle_case_bit:u64 = const() {{"value":32}}
  oracle_folded:u64 = bit.or(v0,oracle_case_bit)
  oracle_letter_start:u64 = const() {{"value":{letters[0]}}}
  oracle_letter_extent:u64 = const() {{"value":{letters[-1]-letters[0]}}}
  oracle_letter_distance:u64 = int.sub.wrap(oracle_folded,oracle_letter_start)
  oracle_letter:bool = compare.le(oracle_letter_distance,oracle_letter_extent)
  oracle_member:bool = bool.or(oracle_digit,oracle_letter)
  oracle_one:u64 = const() {{"value":1}}
  oracle_zero:u64 = const() {{"value":0}}
  v20:u64 = select(oracle_member,oracle_one,oracle_zero)
  ret(v20)
end
'''
    return assemble_program(assembly)


def _directory_alnum_documents(core):
    public = {
        "schema": "hepta.hia.agent.production-scalar-public.v1", "id": DIRECTORY_ALNUM_ID,
        "purpose": "calibration", "provenance": {**DIRECTORY_ALNUM_SOURCE,
            "function_unmodified": True, "whole_parent_maintenance": False},
        "instruction": "Maintain the real release-directory alnum helper f13(v0:u64)->u64. Return 1 exactly for ASCII digits 0..9 and uppercase or lowercase ASCII letters; return 0 for every other u64 value. Preserve the existing schema, module, function/parameter declarations, effects, block and ret(v20) terminator; only its pure scalar operations may change. Retaining the correct original is a valid outcome. A semantically valid proposal still needs the original native artifact checks, measured improvement and complete net deployment benefit before adoption.",
        "specification": {"input": "all u64 values", "returns": "u64 in {0,1}",
            "accepted_characters": "ASCII 0..9, A..Z, a..z", "otherwise": 0,
            "original_may_satisfy_goal": True, "baseline_eligible": True},
        "baseline": core.as_dict(), "baseline_sha256": core.sha256,
        "baseline_assembly": render_assembly(core), "budget": DIRECTORY_ALNUM_BUDGET,
        "native_goal_policy": DIRECTORY_ALNUM_POLICY,
        "objective": {"semantic_goal_required": True, "baseline_eligible": True,
            "metric": "latency_ns", "strict_improvement_required_for_replacement": True,
            "complete_model_measurement_validation_deployment_cost_required": True,
            "unknown_cost_is_zero": False},
    }
    oracle = directory_alnum_oracle()
    hidden = {
        "schema": "hepta.hia.agent.production-scalar-hidden.v1", "id": DIRECTORY_ALNUM_ID,
        "model_input": False, "purpose": "calibration", "expected_baseline_goal_status": "proved",
        "oracle_method": "Independent literal ASCII membership, unsigned modular intervals and case-bit folding; quantified native Core-circuit equivalence, not candidate-generated answers.",
        "oracle_ascii_bytes": list(DIRECTORY_ALNUM_ASCII), "oracle_domain": "all u64 values",
        "reference_core": oracle.as_dict(), "reference_core_sha256": oracle.sha256,
        "workload": {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
            "repetitions": 1, "cases": [{"function": "f13", "arguments": [value],
                "expected": {"status": "returned", "values": [int(value < 128 and value in DIRECTORY_ALNUM_ASCII)]}}
                for value in DIRECTORY_ALNUM_CASES]},
        "finite_cases_prove_complete_domain": False,
    }
    return public, hidden


def _directory_alnum_registration(core, source_raw, preparer):
    public, hidden = _directory_alnum_documents(core)
    files = {"public/task.json": wire(public) + b"\n", "hidden/task.json": wire(hidden) + b"\n",
             "hidden/complete-source.hepta": source_raw}
    registration = {
        "schema": DIRECTORY_ALNUM_SCHEMA, "id": DIRECTORY_ALNUM_ID, "purpose": "calibration",
        "source": DIRECTORY_ALNUM_SOURCE, "preparer_sha256": preparer,
        "files": {name: {"path": name, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                  for name, raw in files.items()},
        "production_component_source": True, "real_repository_request_claimed": False,
        "globally_unseen_claimed": False, "heldout_eligible": False,
        "synthetic_v2_matrix_eligible": False, "whole_parent_maintenance": False,
        "model_calls": 0, "formal_mcp_calls": 0, "installation_qualified": False,
        "learning_boundary": "Only public/task.json is learner input; private source, oracle, workload and coordinator reports stay outside the learner filesystem and prompt.",
    }
    return registration, files, public, hidden


def register_directory_alnum_task(output, source_path):
    """Freeze known real production calibration; never run a model or solver."""
    started = time.monotonic_ns()
    source_raw = _read_regular(source_path)
    core = directory_alnum_projection(source_raw)
    preparer = sha256(_read_regular(Path(__file__))).hexdigest()
    registration, files, _, _ = _directory_alnum_registration(core, source_raw, preparer)
    output = Path(output).absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    for name in ("public", "hidden"):
        (output / name).mkdir(mode=0o700)
    for name, raw in files.items():
        _new_file(output / name, raw)
    _write(output, "REGISTRATION.json", registration)
    _write(output, "PREPARATION.json", {"registration_sha256": sha256(wire(registration) + b"\n").hexdigest(),
        "preparation_wall_ns": time.monotonic_ns() - started, "model_calls": 0, "native_calls": 0})
    return registration


def load_directory_alnum_task(registration_path):
    """Reconstruct every public/private byte, including instructions and scope."""
    path = Path(registration_path).absolute()
    raw = _read_regular(path)
    source_raw = _read_regular(path.parent / "hidden/complete-source.hepta")
    core = directory_alnum_projection(source_raw)
    preparer = sha256(_read_regular(Path(__file__))).hexdigest()
    expected, files, public, hidden = _directory_alnum_registration(core, source_raw, preparer)
    require(raw == wire(expected) + b"\n", "directory registration differs from complete frozen authority")
    for name, content in files.items():
        require(_read_regular(path.parent / name) == content,
                "complete frozen directory task document changed: " + name)
    return {"registration_sha256": sha256(raw).hexdigest(), "public": public, "hidden": hidden,
            "baseline": core, "registration": expected}


def assess_directory_alnum_goal(program):
    """Use the existing native all-width proof with its original fixed budget."""
    from hepta.hia_cnf_native import selected_cnf
    from hepta.hia_optimization import DEFAULT_POLICY, verify_optimization
    started = time.monotonic_ns()
    result = {"schema": "hepta.hia.agent.production-scalar-goal.v1", "status": "unknown",
        "domain": "all u64 values", "policy": DIRECTORY_ALNUM_POLICY,
        "native_proof_attempted": False, "native_solver_invocation_count": 0,
        "finite_samples_used_as_proof": False, "host_solver_fallback_allowed": False}
    try:
        require(DEFAULT_POLICY == DIRECTORY_ALNUM_POLICY, "original native proof budget changed")
        core = verify_program(program)
        oracle = directory_alnum_oracle()
        result.update(core_sha256=core.sha256, oracle_sha256=oracle.sha256)
        native = selected_cnf()
        require(native is not None, "source-bound NativeCnf is not selected; goal remains unknown")
        identity = {"image_sha256": native.image_sha256, "source_sha256": native.admitted_source_sha256}
        require(type(identity["source_sha256"]) is str, "NativeCnf lacks source admission")
        result.update(native_identity=identity, native_proof_attempted=True, native_solver_invocation_count=None)
        proof = verify_optimization(core, oracle, policy=DIRECTORY_ALNUM_POLICY)
        result["verification"] = proof
        require(selected_cnf() is native and identity == {
            "image_sha256": native.image_sha256, "source_sha256": native.admitted_source_sha256},
            "native proof selection changed")
        if proof["status"] == "verified":
            require(proof["solver"]["name"] == "HIA" and
                    proof["solver"]["library_sha256"] == identity["image_sha256"] and
                    proof["claims"]["all_scalar_inputs_in_declared_widths"] is True and
                    proof["obligations"] and all(row["result"] == "unsat" and
                    row["discharge"]["image_sha256"] == identity["image_sha256"] for row in proof["obligations"]),
                    "goal lacks actual source-bound native all-width discharge")
            result["status"] = "proved"
        elif proof["status"] == "rejected" and proof["obligations"]:
            last = proof["obligations"][-1]
            if last["result"] == "sat" and "counterexample_replay" in last:
                result.update(status="refuted", counterexample=last["counterexample_replay"])
        result["reason"] = proof["reason"]
    except Exception as exc:
        result["reason"] = type(exc).__name__ + ": " + str(exc)
    result["wall_ns"] = time.monotonic_ns() - started
    return result


def assess_directory_alnum_candidate(registration_path, candidate_path, output):
    """Return goal evidence and actual assessor costs to an external MCP runner.

    This function performs no model, tool RPC, emission or deployment. Its
    semantic eligibility never substitutes for those separate original gates.
    Only the runner that retained and validated their real receipts can close
    model/measurement/deployment costs or authorize an actual adoption.
    """
    started = time.monotonic_ns()
    before = [resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    task = load_directory_alnum_task(registration_path)
    candidate_raw = _read_regular(candidate_path)
    output = Path(output).absolute()
    output.mkdir(mode=0o700, exist_ok=False)
    _new_file(output / "candidate.input.json", candidate_raw)
    goals = {"baseline": assess_directory_alnum_goal(task["baseline"])}
    try:
        candidate = _json(candidate_raw)
    except Exception as exc:
        goals["candidate"] = {"status": "unknown", "reason": type(exc).__name__ + ": " + str(exc),
            "native_proof_attempted": False, "native_solver_invocation_count": 0, "wall_ns": 0}
    else:
        goals["candidate"] = assess_directory_alnum_goal(candidate)
    for name, goal in goals.items():
        _write(output, name + ".goal.json", goal)
    stable = load_directory_alnum_task(registration_path)["registration_sha256"] == task["registration_sha256"]
    after = [resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
    wall = time.monotonic_ns() - started
    eligible = {name: stable and wall <= DIRECTORY_ALNUM_BUDGET["wall_ns"] and goal["status"] == "proved"
                for name, goal in goals.items()}
    report = {
        "schema": "hepta.hia.agent.production-scalar-assessment.v1", "task_id": DIRECTORY_ALNUM_ID,
        "purpose": "calibration", "registration_sha256": task["registration_sha256"],
        "candidate_input_sha256": sha256(candidate_raw).hexdigest(), "goals": goals,
        "semantic_eligible": eligible, "baseline_may_be_retained": eligible["baseline"],
        "task_and_budget_stable": stable and wall <= DIRECTORY_ALNUM_BUDGET["wall_ns"],
        "decision": "HOLD", "reason": "Semantic eligibility is separate from the original native artifact, performance and complete-cost adoption gates.",
        "adoption_authorized": False, "p1_acceptance": "HOLD", "heldout_eligible": False,
        "model_calls": 0, "formal_mcp_calls": 0, "emission_calls": 0, "adoption_calls": 0,
        "cost": {"scope": "this actual coordinator assessment only",
            "measured_coordinator_wall_ns": wall,
            "cpu_ns": {name: round((b.ru_utime+b.ru_stime-a.ru_utime-a.ru_stime)*1e9)
                for name, a, b in zip(("parent", "children"), before, after)},
            "nested_proof_wall_not_added_again": True,
            "candidate_origin_and_model_cost": None, "native_artifact_measurement_cost": None,
            "deployment_and_future_use_cost": None, "complete_net_benefit_established": False},
        "scope": "Known production scalar calibration and independent native all-u64 goal oracle; no fresh-model, real-MCP, installed-release or whole-parent acceptance.",
    }
    _write(output, "ASSESSMENT.json", report)
    return report
