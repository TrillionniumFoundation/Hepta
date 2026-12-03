"""One original-budget maintenance cell over the admitted real MCP server.

The model proposes public assembly only. All compilation, verification,
evaluation, adoption and rollback use the eleven business tools. Fresh loaded
byte checks consume the exact returned Core/object/final artifacts. This
module does not create heldout tasks, replace an unknown request, authenticate
its own receipts or decide the independent terminal audit label.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time

from tools.hia_agent_native_qualification import Session
from tools.hia_agent_codex_transport import strict_json
from tools.hia_maintenance_evidence import CellJournal, Evidence, encoded, read_regular, write_new
from tools.hia_maintenance_mcp import DurableMCP, PendingOutcome
from tools.hia_maintenance_judge import core_identity
from tools.hia_maintenance_loaded import checked_abi_cases
from tools.hia_maintenance_provider import PUBLIC_FIELDS, request_document
from tools.hia_selfhost_process_owner import run_owned

SCHEMA = "hepta.hia.maintenance-cell.v3"
VARIANTS = ("retain", "candidate.1", "candidate.2", "candidate.3")
NATIVE_NS = 10_000_000_000


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_CELL: " + message)


def integer(value, where, maximum=(1 << 63) - 1):
    require(type(value) is int and 0 <= value <= maximum, "exact bounded " + where)
    return value


def decimal(value, where):
    require(type(value) is str and re.fullmatch(r"0|[1-9][0-9]{0,19}", value), where)
    return integer(int(value), where)


def public_task(value):
    require(type(value) is dict and set(value) == set(PUBLIC_FIELDS), "closed public task")
    require(type(value["id"]) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", value["id"]),
            "registered public task identity")
    require(type(value["baseline_assembly"]) is str
            and 1 <= len(value["baseline_assembly"].encode()) <= 65536, "complete original assembly")
    domain = value["admissible_edit_domain"]
    require(type(domain) is dict and set(domain) == {"schema", "variants"}
            and domain["schema"] == "hepta.hia.maintenance-finite-core-domain.v3"
            and type(domain["variants"]) is list and len(domain["variants"]) == 4,
            "complete finite public domain")
    hashes = []
    for expected, row in zip(VARIANTS, domain["variants"]):
        require(type(row) is dict and set(row) == {"id", "ast", "ast_sha256"}
                and row["id"] == expected and type(row["ast"]) is dict
                and sha256(encoded(row["ast"])).hexdigest() == row["ast_sha256"],
                "all exact canonical domain programs must be registered before a model call")
        core_identity(row["ast"])
        hashes.append(row["ast_sha256"])
    require(len(set(hashes)) == 4, "the incumbent and three alternatives must be distinct")
    objective = value["objective"]
    require(type(objective) is dict and set(objective) == {
        "future_workload_batches", "transition_forecast_ns", "uncertainty_forecast_ns",
        "recovery_forecast_ns", "load_check_forecast_ns"}, "closed common public forecast policy")
    for name, number in objective.items():
        integer(number, name)
    require(1 <= objective["future_workload_batches"] <= 10000, "bounded forecast horizon")
    workload = value["public_workload"]
    require(type(workload) is dict and set(workload) == {
        "schema", "cases", "warmup_iterations", "repetitions"}
        and workload["schema"] == "hepta.hia.agent.workload.v1"
        and type(workload["cases"]) is list and 1 <= len(workload["cases"]) <= 512
        and type(workload["warmup_iterations"]) is int and workload["warmup_iterations"] == 0
        and type(workload["repetitions"]) is int and 1 <= workload["repetitions"] <= 10000
        and workload["repetitions"] * objective["future_workload_batches"] <= 10000,
        "same registered finite actual workload and repetition bound")
    checked_abi_cases(value["export_abi"], workload["cases"], workload["repetitions"])
    abi = value["export_abi"]
    for row in domain["variants"]:
        functions = row["ast"]["functions"]
        require(len(functions) == 1
                and row["ast"].get("exports", [functions[0]["name"]]) == [abi["function"]]
                and functions[0]["name"] == abi["function"]
                and [parameter["type"] for parameter in functions[0]["params"]] == abi["params"]
                and functions[0]["returns"] == abi["returns"]
                and set(functions[0]["effects"]) <= {"trap"},
                "every registered variant must preserve the complete public scalar ABI")
    return deepcopy(value)


class KnownRejection(ValueError):
    def __init__(self, tool, response):
        self.tool, self.response = tool, deepcopy(response)
        super().__init__("known terminal rejection from " + tool)


class RecordingClient:
    def __init__(self, mcp, evidence):
        self.mcp, self.evidence, self.records = mcp, evidence, []

    def call(self, tool, arguments, *, expected_status="completed"):
        response = self.mcp.call(tool, deepcopy(arguments))
        record = {"tool": tool, "arguments": deepcopy(arguments), "response": deepcopy(response)}
        self.records.append(self.evidence.put(record))
        if expected_status is not None and response["status"] != expected_status:
            raise KnownRejection(tool, response)
        return response

    def result(self, tool, arguments):
        return self.call(tool, arguments)["result"]


class MCPBackend:
    def __init__(self, admission, journal, *, root, cell_id, public):
        self.admission, self.journal, self.evidence = admission, journal, journal.evidence
        self.root, self.public = Path(root), public_task(public)
        self.native_work_ns = 0
        self.native_outcomes_complete = True
        self.observer_sequence = 0
        self.slot = "hia-maintenance/" + cell_id + "/slot"
        require(len(self.slot) <= 192, "cell-specific actual adoption slot")
        self.mcp = DurableMCP(command=admission.command, cwd=admission.cwd, env=admission.environment,
            catalog_raw=admission.catalog_raw, journal_path=self.root / "MCP.jsonl",
            origin_ns=journal.origin_ns, deadline_ns=journal.deadline_ns,
            parent_binding=admission.binding, check_parent=admission.check_parent)
        self.client = RecordingClient(self.mcp, self.evidence)
        self.session = None
        self.baseline = self.initial_adoption = None
        self.current = {"generation": "0", "epoch": "0"}
        self.original_task_sha256 = sha256(encoded(self.public)).hexdigest()

    def phase(self, name, label, operation):
        return self.journal.run(name, label, operation)

    def connect(self):
        self.mcp.connect()
        return {"connected": True, "parent_binding_sha256": self.evidence.put(self.admission.binding)}

    def disconnect(self):
        self.mcp.disconnect()
        return {"disconnected": True, "pending_original_request": deepcopy(self.mcp.pending)}

    def _budget(self, candidates):
        remaining = self.journal.costs()["remaining_wall_ns"]
        require(remaining >= 1_000_000, "original context allowance exhausted")
        return {"max_candidates": candidates, "max_model_tokens": 32768,
                "max_total_wall_ms": max(1, min(180000, remaining // 1_000_000)),
                "max_native_wall_ms": 10000, "max_memory_bytes": "536870912"}

    def _read(self, reference):
        raw = self.session.read(reference)
        require(self.evidence.put(raw, binary=True) == reference["sha256"], "complete returned artifact differs")
        return raw

    def _json(self, reference):
        return strict_json(self._read(reference))

    def _core(self, candidate):
        raw = self._read(candidate)
        document = strict_json(raw)
        require(encoded(document) == raw, "MCP candidate is not the complete canonical Core")
        matches = [row for row in self.public["admissible_edit_domain"]["variants"]
                   if row["ast_sha256"] == candidate["sha256"] and encoded(row["ast"]) == raw]
        if len(matches) != 1:
            raise KnownRejection("finite-public-edit-domain", {
                "status": "rejected", "error": {"code": "OUTSIDE_REGISTERED_DOMAIN"},
                "candidate": deepcopy(candidate)})
        return matches[0]["id"], raw

    def initialize(self):
        self.phase("discovery", "connect exact admitted real MCP", self.connect)
        def discover():
            self.session = Session(self.client, prefix="hia-maintenance/" + self.journal.cell_id + "/requests")
            return {"manifest": self.session.manifest, "discovery": self.session.discovery}
        self.phase("discovery", "discover actual tool profiles and manifest", discover)
        self.phase("setup", "freeze original import context", lambda: self.session.freeze(
            self.public["public_workload"], budget=self._budget(1)))
        baseline = self.phase("setup", "import actual original assembly", lambda:
                              self.session.import_program(self.public["baseline_assembly"], format="hia-asm.v1"))
        variant, unused = self._core(baseline)
        require(variant == "retain", "original assembly does not name the registered incumbent")
        inspected = self.phase("discovery", "inspect actual unchanged original Core", lambda:
            self.client.result("hia_inspect", self.session.arguments(mutable=False,
                program=baseline, view="summary")))
        self._json(inspected["view_artifact"])
        objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "latency_ns",
                     "required_claims": ["core_admission", "behavior_equivalence", "encoding_check"],
                     "allow_unchanged": True, "min_improvement_ratio": 0.0}
        self.phase("setup", "freeze shared public workload and original baseline", lambda:
                   self.session.freeze(self.public["public_workload"], baseline=baseline,
                                       objective=objective, budget=self._budget(3)))
        self.baseline = self.build(baseline, baseline, variant)
        evaluated = self.evaluate(self.baseline)
        self.baseline.update(evaluation=evaluated)
        self.initial_adoption = self.adopt(self.baseline, label="establish actual incumbent slot")
        return deepcopy(self.baseline)

    def build(self, candidate, baseline, variant):
        proof = self.phase("verification", "verify full public Core and equivalence", lambda:
            self.session.verify(candidate, base=baseline, claims=["core_admission", "behavior_equivalence"]))
        self._json(proof["verification_receipt"])
        if not proof["checks"] or not all(row["status"] == "proved" for row in proof["checks"]):
            raise KnownRejection("public-proof-eligibility", {"status": "rejected",
                "original_completed_result": proof,
                "reason": "actual public proof obligations did not all pass"})
        emitted = self.phase("emission", "emit actual direct shared artifact", lambda:
            self.session.emit(candidate, receipts=[proof["verification_receipt"]]))
        require(emitted.get("codegen_backend") == "hia-direct"
                and emitted.get("llvm_codegen_used") is False
                and emitted.get("external_assembler_used") is False
                and emitted.get("candidate") == candidate, "actual emission identity or backend differs")
        encoding = self.phase("verification", "independently check returned encoding", lambda:
                              self.session.encoding(candidate, emitted))
        self._json(encoding["verification_receipt"])
        if not encoding["checks"] or not all(row["status"] == "proved" for row in encoding["checks"]):
            raise KnownRejection("public-encoding-eligibility", {"status": "rejected",
                "original_completed_result": encoding,
                "reason": "actual encoding proof did not pass"})
        receipt = self._json(emitted["build_receipt"])
        require(receipt.get("core_sha256") == candidate["sha256"]
                and receipt.get("native_artifact") == emitted["native_artifact"]
                and type(receipt.get("object_artifact")) is dict
                and receipt.get("object_sha256") == receipt["object_artifact"].get("sha256"),
                "build receipt lost the exact Core/object/final relationship")
        _, core = self._core(candidate)
        obj, final = self._read(receipt["object_artifact"]), self._read(emitted["native_artifact"])
        return {"variant_id": variant, "candidate": candidate, "emitted": emitted,
                "verification_receipts": [proof["verification_receipt"], encoding["verification_receipt"]],
                "program_sha256": sha256(core).hexdigest(), "object_sha256": sha256(obj).hexdigest(),
                "final_sha256": sha256(final).hexdigest(), "final_bytes": len(final),
                "build_receipt_sha256": emitted["build_receipt"]["sha256"]}

    def propose(self, assembly, *, existing_variants=()):
        candidate = self.phase("search", "import original model proposal without repair", lambda:
                              self.session.import_program(assembly, format="hia-asm.v1"))
        variant, unused = self._core(candidate)
        if variant in existing_variants:
            raise KnownRejection("finite-public-edit-domain", {
                "status": "rejected", "error": {"code": "ALREADY_EVALUATED_REGISTERED_VARIANT"},
                "candidate": deepcopy(candidate), "variant_id": variant})
        built = self.build(candidate, self.baseline["candidate"], variant)
        built["evaluation"] = self.evaluate(built)
        return built

    def evaluate(self, candidate):
        original = candidate if self.baseline is None else self.baseline
        result = self.phase("evaluation", "measure exact pair through real MCP", lambda:
            self.session.evaluate(original["emitted"], candidate["emitted"],
                                  receipts=candidate["verification_receipts"]))
        measures, costs = self._json(result["measurements"]), self._json(result["full_cost_ledger"])
        self._json(result["evaluation_receipt"])
        if result["termination_confirmed"] is not True or result["report_complete"] is not True:
            self.native_outcomes_complete = False
            raise PendingOutcome("original public native operation is not completely terminal")
        observed = decimal(costs["native_child_wall_ns"], "actual native child wall cost")
        self.native_work_ns += observed
        require(self.native_work_ns <= NATIVE_NS, "original cumulative native allowance exhausted")
        require(measures["metric"] == "latency_ns"
                and measures["candidate_artifact"] == candidate["emitted"]["native_artifact"]
                and measures["baseline_artifact"] == original["emitted"]["native_artifact"],
                "public measurement identity differs")
        if (result["planned_workload_complete"] is not True
                or result["outcome"] not in {"improved", "unchanged", "regressed"}):
            raise KnownRejection("public-workload-eligibility", {"status": "rejected",
                "original_completed_result": result, "measurements": measures, "full_cost_ledger": costs,
                "reason": "complete correct public workload required"})
        return {"result": result, "measurements": measures, "full_cost_ledger": costs,
                "candidate_ns": decimal(measures["candidate_value"], "observed candidate workload"),
                "baseline_ns": decimal(measures["baseline_value"], "observed original workload")}

    def row(self, identifier, built):
        objective = self.public["objective"]
        retain = identifier == "retain"
        immediate = built["evaluation"]["candidate_ns"]
        transition = 0 if retain else objective["transition_forecast_ns"]
        future = immediate * objective["future_workload_batches"]
        return {"id": identifier, "public_quality_complete": True,
                "artifact_sha256": built["final_sha256"], "artifact_bytes": built["final_bytes"],
                "support_sha256": self.evidence.put(built), "immediate_ns": immediate,
                "transition_ns": transition, "future_use_ns": future,
                "uncertainty_ns": objective["uncertainty_forecast_ns"],
                "remaining_execution_ns": transition + future + objective["recovery_forecast_ns"]
                    + objective["load_check_forecast_ns"]}

    def adopt(self, built, *, label="deploy exact selected artifact"):
        args = self.session.arguments(target_slot=self.slot, expected_current=deepcopy(self.current),
            candidate_artifact=built["emitted"]["native_artifact"],
            evaluation_receipt=built["evaluation"]["result"]["evaluation_receipt"],
            verification_receipts=built["verification_receipts"])
        response = self.phase("adoption", label, lambda: self.client.call("hia_adopt", args))
        result = response["result"]
        require(result["active_artifact"] == built["emitted"]["native_artifact"]
                and result["previous"] == self.current and result["target_slot"] == self.slot,
                "actual deployment changed the artifact, slot or original generation")
        self.current = deepcopy(result["current"])
        return {"arguments": args, "response": response,
                "receipt": self._json(result["adoption_receipt"])}

    def loaded(self, built, adoption, *, label):
        def actual():
            self.observer_sequence += 1
            directory = self.root / ("loaded." + str(self.observer_sequence))
            directory.mkdir(mode=0o700, exist_ok=False)
            remaining = min(self.journal.costs()["remaining_wall_ns"], NATIVE_NS - self.native_work_ns)
            require(remaining >= 100_000_000, "no original independent load/call allowance")
            request = {"schema": "hepta.hia.maintenance-loaded-scalar.v3",
                **{key: built[key] for key in ("program_sha256", "object_sha256", "final_sha256")},
                "export_abi": self.public["export_abi"], "cases": self.public["public_workload"]["cases"],
                "repetitions": self.public["public_workload"]["repetitions"]
                    * self.public["objective"]["future_workload_batches"],
                "original_deadline_ns": self.journal.deadline_ns,
                "original_boot_id": self.journal.boot_id, "affinity": sorted(os.sched_getaffinity(0)),
                "parent_binding_sha256": self.evidence.put(self.admission.binding),
                "mcp_adoption_receipt_sha256": adoption["response"]["result"]["adoption_receipt"]["sha256"]}
            write_new(directory / "request.json", encoded(request) + b"\n")
            command = self.child_command("tools.hia_maintenance_loaded", [
                "--request", str(directory / "request.json"), "--output", str(directory / "observation")])
            for name, key in (("program", "program_sha256"), ("object", "object_sha256"), ("final", "final_sha256")):
                command.extend(("--" + name, str(self.evidence.root / "objects" / built[key])))
            owner, elapsed = self.own_native(command, directory, remaining)
            owner_digest = self.evidence.put(owner)
            require(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
                    and owner["cleanup"]["complete"] is True and owner["cleanup"]["observed_echild"] is True,
                    "independent loaded operation lacks complete original owner termination")
            raw = read_regular(directory / "observation/RESULT.json", 16 << 20, mode=0o400)
            observed = strict_json(raw)
            require(observed["status"] == "passed" and observed["subject"] == {
                key: built[key] for key in ("program_sha256", "object_sha256", "final_sha256")}
                and observed["original_deadline_ns"] == self.journal.deadline_ns
                and self.native_work_ns <= NATIVE_NS,
                "independent exact-byte use or cumulative original budget did not pass")
            return {"observation_sha256": self.evidence.put(raw, binary=True),
                    "owner_receipt_sha256": owner_digest, "observation": observed,
                    "observed_outer_wall_ns": elapsed,
                    "cumulative_native_work_ns": self.native_work_ns}
        return self.phase("downstream_use", label, actual)

    def child_command(self, module, arguments):
        # The captured observer package supplies actual native policy resources.
        # A fresh child must use that same package instead of silently selecting
        # a source checkout without its admitted images.
        import hepta
        source = Path(__file__).resolve().parents[1]
        package_root = Path(hepta.__file__).resolve(strict=True).parents[1]
        entry = ("import runpy,sys;source=sys.argv.pop(1);package=sys.argv.pop(1);"
                 "module=sys.argv.pop(1);sys.path.insert(0,source);sys.path.insert(0,package);"
                 "runpy.run_module(module,run_name='__main__')")
        return [sys.executable, "-I", "-B", "-c", entry, str(source), str(package_root), module, *arguments]

    def own_native(self, command, directory, remaining):
        started = time.monotonic_ns()
        try:
            owner = run_owned(command, cwd=Path(__file__).resolve().parents[1],
                env={key: value for key, value in os.environ.items()
                     if key in {"PATH", "LANG", "LC_ALL", "TMPDIR"}} | {"PYTHONDONTWRITEBYTECODE": "1"},
                stdout_path=directory / "stdout", stderr_path=directory / "stderr",
                receipt_path=directory / "owner.json", qualification_seconds=remaining / 1e9,
                cleanup_seconds=3)
        except BaseException as error:
            self.native_outcomes_complete = False
            raise PendingOutcome("original native supervisor outcome is not observed") from error
        finally:
            elapsed = time.monotonic_ns() - started
            self.native_work_ns += elapsed
        self.evidence.put(owner)
        if (owner.get("returncode") is None or owner.get("cleanup", {}).get("complete") is not True
                or owner.get("cleanup", {}).get("observed_echild") is not True):
            self.native_outcomes_complete = False
            raise PendingOutcome("original native owner lacks complete terminal cleanup")
        return owner, elapsed

    def choose(self, arm, pool, ndu_bridge):
        def actual():
            directory = self.root / "selection"
            directory.mkdir(mode=0o700, exist_ok=False)
            now = time.monotonic_ns()
            remaining = min(self.journal.deadline_ns - now, NATIVE_NS - self.native_work_ns)
            require(remaining >= 100_000_000, "no original native policy allowance")
            request = {"schema": "hepta.hia.maintenance-owned-selection.v3", "arm": arm,
                "pool": pool, "objective_sha256": sha256(encoded(self.public["objective"])).hexdigest(),
                "generation": 1, "ndu_bridge": ndu_bridge,
                "parent_binding_sha256": self.evidence.put(self.admission.binding),
                "original_deadline_ns": self.journal.deadline_ns,
                "original_boot_id": self.journal.boot_id, "native_deadline_ns": now + remaining,
                "native_allowance_ns": remaining, "affinity": sorted(os.sched_getaffinity(0))}
            write_new(directory / "request.json", encoded(request) + b"\n")
            command = self.child_command("tools.hia_maintenance_selection", [
                "--request", str(directory / "request.json"), "--output", str(directory / "observation")])
            remaining = request["native_deadline_ns"] - time.monotonic_ns()
            require(remaining > 0, "native policy setup consumed its original remainder")
            owner, elapsed = self.own_native(command, directory, remaining)
            require(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0,
                    "original native policy process failed")
            raw = read_regular(directory / "observation/RESULT.json", 16 << 20, mode=0o400)
            observed = strict_json(raw)
            require(observed["status"] == "completed"
                    and observed["request_sha256"] == sha256(encoded(request)).hexdigest()
                    and observed["original_deadline_ns"] == self.journal.deadline_ns
                    and observed["native_deadline_ns"] == request["native_deadline_ns"]
                    and self.native_work_ns <= NATIVE_NS, "original exact native policy result differs")
            result = observed["selection"]
            result["owned_observation_sha256"] = self.evidence.put(raw, binary=True)
            result["owner_receipt_sha256"] = self.evidence.put(owner)
            result["observed_outer_wall_ns"] = elapsed
            result["cumulative_native_work_ns"] = self.native_work_ns
            return result
        return self.phase("controller", "same-objective native policy with original owner", actual)

    def recover(self, selected, adoption):
        self.phase("recovery", "close original stdio connection", self.disconnect)
        self.phase("recovery", "restart exact MCP binary with original config and state", self.connect)
        replay = self.phase("recovery", "observe exact original adoption request", lambda:
                            self.client.call("hia_adopt", deepcopy(adoption["arguments"])))
        require(encoded(replay) == encoded(adoption["response"]), "original adoption replay changed")
        current_bytes = self._read(replay["result"]["active_artifact"])
        require(sha256(current_bytes).hexdigest() == selected["final_sha256"], "restart returned different active bytes")
        used = self.loaded(selected, adoption, label="use exact selected image after MCP restart")
        args = self.session.arguments(target_slot=self.slot, expected_current=deepcopy(self.current),
            retained_generation=self.initial_adoption["response"]["result"]["current"]["generation"],
            reason="registered maintenance recovery restores the exact retained original")
        rolled = self.phase("recovery", "rollback to the retained original generation", lambda:
                            self.client.call("hia_rollback", args))
        require(rolled["result"]["active_artifact"] == self.baseline["emitted"]["native_artifact"]
                and rolled["result"]["previous"] == self.current
                and rolled["result"]["past_effects_reversed"] is False,
                "rollback did not restore the exact retained original")
        self.current = deepcopy(rolled["result"]["current"])
        rollback_receipt = self._json(rolled["result"]["rollback_receipt"])
        # The original adoption reference is evidence of the original image;
        # the separate real rollback receipt authenticates this recovery state.
        original_used = self.loaded(self.baseline, self.initial_adoption,
                                    label="use retained original after actual rollback")
        return {"replayed_adoption": replay, "selected_use_after_restart": used,
                "rollback": rolled, "rollback_receipt": rollback_receipt,
                "original_use_after_rollback": original_used,
                "terminal_active_artifact": deepcopy(rolled["result"]["active_artifact"]),
                "selected_decision_image_is_preserved_before_registered_rollback": True}

    def close(self):
        self.mcp.close()


def run_cell(*, public, cell_id, arm, owner_interval, admission, provider, output,
             grammar, calibration=(), ndu_bridge=None, phase="heldout"):
    """Execute one cell; a separate owner and terminal audit must qualify it.

    Caller must use the immutable original 180+3 owner request. The provider
    interface may deliver a separately owned remote result, but its receipt
    must retain its own raw usage and actual completion on the timing host.
    """
    require(type(phase) is str and phase in {"calibration", "heldout"},
            "registered original learner phase")
    public = public_task(public)
    require(type(calibration) in {tuple, list} and len(calibration) <= 2,
            "only this arm's two original calibration results")
    require(phase != "calibration" or not calibration,
            "calibration phase cannot receive earlier task feedback")
    output = Path(output).absolute()
    evidence = Evidence(output)
    journal = CellJournal(evidence, cell_id=cell_id, arm=arm, task_id=public["id"],
        budget={"wall_ns": 180_000_000_000, "model_tokens": 32768},
        origin_ns=owner_interval["origin_ns"], deadline_ns=owner_interval["deadline_ns"],
        boot_id=owner_interval["boot_id"], cohort=phase)
    backend, submitted, turns, history = None, [], [], []
    report = {"schema": SCHEMA, "cell_id": cell_id, "task_id": public["id"], "arm": arm, "phase": phase,
              "status": "unsettled", "public_task_sha256": evidence.put(public),
              "protocol_and_tasks_are_frozen_by_this_function": False,
              "independent_terminal_label": "UNSETTLED", "evidence_authenticated": False,
              "whole_study_qualified": False, "provider_turns": turns, "proposals": submitted,
              "decision": None, "actual_deployment": None, "recovery": None}
    try:
        backend = MCPBackend(admission, journal, root=output, cell_id=cell_id, public=public)
        baseline = backend.initialize()
        pool, builds = [backend.row("retain", baseline)], {"retain": baseline}
        for number in range(1, 4):
            backend.phase("discovery", "close MCP before separately owned provider turn", backend.disconnect)
            request = request_document(public, history, journal.costs(), grammar, calibration=calibration)
            costs = journal.costs()
            answer = journal.run("model", "original proposal turn " + str(number), lambda:
                provider.invoke(request, evidence, output / ("provider." + str(number)),
                    remaining_wall_ns=costs["remaining_wall_ns"], remaining_tokens=costs["remaining_tokens"]), model=True)
            turns.append({"index": number, "receipt_sha256": evidence.put(answer),
                          "timing_host_observed_end_ns": time.monotonic_ns(), "receipt": answer})
            if answer.get("provider_process_and_usage_settled") is not True:
                raise PendingOutcome("original provider process or complete usage is unsettled")
            require(answer.get("within_original_remaining_allowance") is True,
                    "original settled provider exhausted its remaining allowance")
            if answer.get("recoverable_content_rejection") is True:
                history.append({"attempt": number, "status": "rejected", "reason": answer["content_error"]})
                continue
            require(answer["status"] == "completed" and answer["answer"] is not None,
                    "provider did not complete the original proposal")
            if answer["answer"]["assembly"] is None:
                report["model_explicit_stop"] = True
                break
            backend.phase("discovery", "reconnect same admitted MCP after settled provider", backend.connect)
            try:
                built = backend.propose(answer["answer"]["assembly"], existing_variants=tuple(builds))
            except KnownRejection as rejected:
                feedback = {"attempt": number, "status": "rejected", "tool": rejected.tool,
                            "response": rejected.response}
                history.append(feedback)
                submitted.append(feedback)
                continue
            identifier = built["variant_id"]
            builds[identifier] = built
            pool = [backend.row(key, builds[key]) for key in VARIANTS if key in builds]
            feedback = {"attempt": number, "status": "completed", "variant_id": built["variant_id"],
                        "public_measurements": built["evaluation"]["measurements"],
                        "observed_costs": journal.costs()}
            history.append(feedback)
            submitted.append({"attempt": number, "selection_id": identifier,
                              "build_sha256": evidence.put(built), "feedback": feedback})
        if backend.mcp.transport is None:
            backend.phase("discovery", "reconnect same MCP for terminal decision", backend.connect)
        selection = backend.choose(arm, pool, ndu_bridge)
        report["decision"] = selection
        require(selection["selected_id"] is not None, "no feasible original-budget decision")
        built = builds[selection["selected_id"]]
        adoption = backend.initial_adoption if selection["decision"] == "retain" else backend.adopt(built)
        report["actual_deployment"] = adoption
        report["selected_variant_id"] = built["variant_id"]
        report["selected_artifact"] = {"bytes": built["final_bytes"], "sha256": built["final_sha256"]}
        report["actual_selected_use"] = backend.loaded(built, adoption, label="use actual decision image")
        report["recovery"] = backend.recover(built, adoption)
        report["status"] = "completed"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
        report["status"] = "unknown" if isinstance(error, PendingOutcome) else "failed"
    finally:
        try:
            journal.close(lambda: backend.close() if backend is not None else None)
        except BaseException as error:
            report["cleanup_error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
            report["status"] = "unknown"
        report["costs"] = journal.result()
        report["native_work_ns"] = None if backend is None else backend.native_work_ns
        report["native_outcomes_complete"] = True if backend is None else backend.native_outcomes_complete
        report["original_pending_mcp_request"] = None if backend is None else deepcopy(backend.mcp.pending)
        report["original_mcp_wire_calls"] = 0 if backend is None else backend.mcp.wire_calls
        if not report["costs"]["child_measurement_within_original_budget"]:
            unsettled = (report["status"] == "unknown"
                         or report["original_pending_mcp_request"] is not None
                         or report["costs"]["pending_phase"] is not None
                         or not report["costs"]["model_usage_complete"])
            report["status"] = "unknown" if unsettled else "failed"
        report["full_original_owner_receipt_required"] = True
        evidence.named("CELL-RESULT.json", report)
    return report
