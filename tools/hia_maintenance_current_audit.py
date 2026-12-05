"""Explicit current-profile independent-audit producer.

This API consumes the real current four-arm readback and parent/support
capabilities. It reuses the unchanged committed task grammar, actual MCP
operations, complete native checks and chronological ABBA observer. No legacy
provider evidence or legacy admission capability is constructed.

An original external owner must contain this entire producer in its existing
180+3 interval. This module does not launch that owner, publish private input,
authenticate a terminal audit or qualify a task/study result. The separate
current launcher, terminal physical reader and assessment retain those duties.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import time

from tools import hia_maintenance_audit as shared
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_submissions as submissions
from tools import hia_maintenance_current_parent as parent_reader
from tools import hia_maintenance_current_support as support_reader

SCHEMA = "hepta.hia.maintenance-current-independent-audit.v1"
SELF = "tools/hia_maintenance_current_audit.py"
SHARED_GIT_BLOBS = {
    "tools/hia_maintenance_audit.py": "24ed71e6cffb0eb2e5b9141ba2db1deb3797d703",
    "tools/hia_maintenance_cell.py": "af6c3103949677007287d8796f661c6fceb9805b",
    "tools/hia_maintenance_evidence.py": "f1532bc9dc08f4eeffa58eab0f64c36b21df577b",
    "tools/hia_maintenance_loaded.py": "c1f08509726177d2a76f151e588309325b9fcc43",
}
require, pin, judge = shared.require, shared.pin, shared.judge
encoded, Evidence, CellJournal = shared.encoded, shared.Evidence, shared.CellJournal
MCPBackend, KnownRejection, PendingOutcome = shared.MCPBackend, shared.KnownRejection, shared.PendingOutcome
public_task, WORK_NS, NATIVE_NS, MAX_RAW = shared.public_task, shared.WORK_NS, shared.NATIVE_NS, shared.MAX_RAW
VARIANTS, AbsentPrivateInput = shared.VARIANTS, shared.AbsentPrivateInput
original_interval, within = shared.original_interval, shared.within
private_input_absent, checked_commitment, checked_private = (shared.private_input_absent,
    shared.checked_commitment, shared.checked_private)
timing_environment, observe_domain, measured_action = (shared.timing_environment,
    shared.observe_domain, shared.measured_action)


def _source_admission(study):
    submissions._source_admission(study)
    for module, name in ((sys.modules[__name__], SELF),
                        *((sys.modules[name[:-3].replace('/', '.')], name) for name in SHARED_GIT_BLOBS)):
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                "current independent audit must use its frozen complete study source")
        runner.source_bytes(study.root, name, study.files[name])
        if name in SHARED_GIT_BLOBS:
            require(study.files[name]["git_blob"] == SHARED_GIT_BLOBS[name],
                    "original audit primitives changed without an explicit current profile")


def _closed(closed, interval):
    require(type(closed) is submissions.ClosedSubmissionSet,
            "actual current four-submission readback capability required")
    require(type(interval) is dict and type(interval.get("deadline_ns")) is int
            and closed.binding["audit_deadline_ns"] == interval["deadline_ns"],
            "private audit attempted to replace the original current readback deadline")
    original_interval(interval)
    closed.check_files()
    within(interval)


def receive_private(absent, closed, *, interval, evidence):
    require(type(absent) is AbsentPrivateInput and not absent.received,
            "original absent input can be received only once")
    _closed(closed, interval)
    path = Path(absent.reference["path"])
    # Submission and manifest readback can take real time. The first absent
    # observation does not authorize input that arrived during that readback.
    parent = path.parent.stat()
    require((parent.st_dev, parent.st_ino, parent.st_mode, parent.st_uid, parent.st_gid)
            == absent.parent_physical and path.parent.resolve(strict=True) == path.parent,
            "private input publication directory changed before readiness")
    try:
        path.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("E_HIA_MAINTENANCE_AUDIT: private input arrived before original readiness publication")
    # The external judge reads this complete receipt before sending this one
    # committed bundle. No other task's private bytes need to reach this host.
    evidence.named("PRIVATE-INPUT-READY.json", {
        "schema": "hepta.hia.maintenance-current-private-input-ready.v1", "task_id": closed.public["id"],
        "phase": closed.phase, "plan_sha256": closed.binding["plan"]["sha256"],
        "submissions_sha256": sha256(encoded(closed.binding)).hexdigest(),
        "audit_commitment_sha256": closed.binding["audit_commitment_sha256"],
        "private_reference": absent.reference, "original_deadline_ns": interval["deadline_ns"],
        "original_boot_id": interval["boot_id"], "ready_ns": time.monotonic_ns(),
        "private_path_was_absent_before_submission_admission": True})
    while True:
        within(interval)
        parent = path.parent.stat()
        require((parent.st_dev, parent.st_ino, parent.st_mode, parent.st_uid, parent.st_gid)
                == absent.parent_physical and path.parent.resolve(strict=True) == path.parent,
                "private input publication directory changed")
        try:
            path.lstat()
        except FileNotFoundError:
            time.sleep(min(0.025, max(0, interval["deadline_ns"] - time.monotonic_ns()) / 1e9))
            continue
        _closed(closed, interval)
        raw, physical = runner.read_reference(absent.reference)
        absent.received = True
        within(interval)
        return raw, physical


def read_private(closed, plan, commitment_reference, private_reference, *, interval, evidence, absent=None):
    """Only this gate opens the judge's private files; no raw dict grants entry."""
    _closed(closed, interval)
    study = runner.Study(closed.binding["study"])
    _source_admission(study)
    plan_raw = closed.ref_bytes(closed.binding["plan"])
    expected = runner.validate_plan(plan_raw, closed.binding["plan"]["sha256"])
    require(encoded(plan) == encoded(expected), "private audit received another complete frozen plan")
    # Both references may identify files copied from the judge after closure.
    # Their complete immutable bytes must still match the pre-model commitment.
    runner.file_reference(commitment_reference)
    require(commitment_reference["sha256"] == plan["audit_commitment_sha256"]
            == closed.binding["audit_commitment_sha256"] and commitment_reference["mode"] == 0o400,
            "private manifest is not the original public plan's digest commitment")
    raw, physical = runner.read_reference(commitment_reference)
    commitment = checked_commitment(raw, plan["audit_commitment_sha256"], plan)
    evidence.put(raw, binary=True)
    rows = [row for row in commitment["tasks"] if row["task_id"] == closed.public["id"]]
    require(len(rows) == 1 and rows[0]["phase"] == closed.phase
            and rows[0]["public_sha256"] == sha256(encoded(closed.public)).hexdigest(),
            "no matching original private task commitment")
    runner.file_reference(private_reference)
    require({key: private_reference[key] for key in ("bytes", "sha256")} == rows[0]["private_bundle"]
            and private_reference["mode"] == 0o400, "private task reference changed its frozen byte identity")
    require(type(absent) is AbsentPrivateInput and absent.reference == private_reference,
            "private input must have been absent before original submission admission")
    within(interval)
    private_raw, private_physical = receive_private(absent, closed, interval=interval, evidence=evidence)
    private, sets = checked_private(private_raw, rows[0], commitment, closed.public)
    evidence.put(private_raw, binary=True)
    registration_sha = evidence.put(private["registration"])
    for rows in sets.values():
        evidence.put(rows)
    references = [(deepcopy(commitment_reference), physical), (deepcopy(private_reference), private_physical)]
    within(interval)
    return private, sets, registration_sha, references


def parent_registration(admission):
    """Derive compact judge fields only from an actually admitted parent."""
    require(type(admission) is parent_reader.CurrentParentAdmission, "actual current parent reader required")
    parent_reader.source_clock(admission._request["owner_interval"])
    binding = admission.check_parent()
    root = Path(binding["campaign"])
    acceptance_raw, _ = runner.read_regular(root / "native/acceptance/report.json", 256 << 20, 0o600)
    outer_raw, _ = runner.read_regular(root / "report.json", 256 << 20, 0o600)
    require(pin(acceptance_raw) == binding["acceptance_report"] and pin(outer_raw) == binding["outer_report"],
            "original complete admitted parent reports changed")
    acceptance, outer = map(runner.strict_json, (acceptance_raw, outer_raw))
    require(acceptance["status"] == outer["status"] == "PASS", "original same-source parent is not qualified")
    distribution = acceptance["distribution_inputs"][0]
    compiler_raw, _ = runner.read_regular(Path(distribution["compiler"]), MAX_RAW)
    checker_raw, _ = runner.read_regular(Path(distribution["depot"]) / "hia-safe-core-prove", MAX_RAW)
    require(pin(checker_raw) == distribution["members"]["hia-safe-core-prove"],
            "actual native checker differs from the admitted installation")
    compact = {
        "hepta_source": binding["sources"]["hepta"]["commit"], "hepta_tree": binding["sources"]["hepta"]["tree"],
        "runtime_source": binding["sources"]["runtime"]["commit"], "runtime_tree": binding["sources"]["runtime"]["tree"],
        "catalog_sha256": binding["catalog"]["sha256"], "package_sha256": distribution["package_sha256"],
        "compiler_sha256": sha256(compiler_raw).hexdigest(), "checker_sha256": sha256(checker_raw).hexdigest(),
        "installation_sha256": sha256(encoded(binding["installed_binding"])).hexdigest(),
        "source_inventory_sha256": outer["complete_source_inventory"]["sha256"],
        "acceptance_sha256": binding["acceptance_report"]["sha256"],
    }

    require(encoded(admission.check_parent()) == encoded(binding),
            "complete current F/D/R parent changed during compact registration")
    return compact


def run_audit(*, plan_path, expected_plan_sha256, task_id, audit_id, owner_interval,
              admission, support, commitment_reference, private_reference, output):
    """Produce original observations; a source-pinned owner/reader must finish."""
    interval = original_interval(owner_interval)
    require(type(admission) is parent_reader.CurrentParentAdmission
            and type(support) is support_reader.SupportedPackage,
            "same actual current parent/support admission required")
    require(encoded(admission._request["owner_interval"]) == encoded(interval),
            "current independent audit cannot replace the original full owner interval")
    judge.identifier(audit_id, "original independent audit id")
    evidence = Evidence(output)
    journal = CellJournal(evidence, cell_id=audit_id, arm=None, task_id=task_id,
        budget={"wall_ns": WORK_NS, "model_tokens": 0}, origin_ns=interval["origin_ns"],
        deadline_ns=interval["deadline_ns"], boot_id=interval["boot_id"], scope="independent_audit")
    report = {"schema": SCHEMA, "audit_id": audit_id, "task_id": task_id, "status": "unknown",
        "owner_interval": interval, "private_inputs_read": False, "private_inputs_opened_ns": None,
        "all_four_original_submissions_closed": False, "builds": {}, "transition_events": [],
        "recoveries": {}, "native_observation": None, "model_calls": 0, "additional_learner_attempts": 0,
        "evidence_authenticated": False, "qualified_task_label": "UNSETTLED", "whole_study_qualified": False,
        "full_original_owner_receipt_required": True, "independent_physical_reader_required": True}
    backend = closed = None
    references = []
    try:
        absent = private_input_absent(private_reference)
        def close_originals():
            nonlocal closed
            closed = submissions.read_submissions(plan_path, expected_plan_sha256, task_id,
                admission=admission, support=support, deadline_ns=interval["deadline_ns"])
            # Capabilities remain local; the immutable ledger contains only
            # the full binding returned by the already completed reader.
            return closed.binding
        journal.run("setup", "read all four original closed submissions", close_originals)
        report["all_four_original_submissions_closed"] = True
        report["submissions_sha256"] = evidence.put(closed.binding)
        report["submission_provider_observations"] = closed.provider_observations
        public = public_task(closed.public)
        plan_raw, _ = runner.read_regular(Path(plan_path), runner.LIMIT)
        plan = runner.validate_plan(plan_raw, expected_plan_sha256)
        study = runner.Study(plan["study"])
        _source_admission(study)
        report["current_parent_binding_sha256"] = closed.binding["parent_binding_sha256"]
        report["current_profile"] = closed.binding["current_profile"]
        source_protocol = study.root / "benchmarks/hia_agent_maintenance_v3/PROTOCOL.json"
        protocol_raw, _ = runner.source_bytes(study.root, str(source_protocol.relative_to(study.root)),
                                              study.files[str(source_protocol.relative_to(study.root))])
        within(interval)
        # The original owner started after every arm endpoint, including known
        # failed cells. A new audit cannot hide a still-running learner.
        for arm in closed.arms.values():
            owner = arm["owner"]
            endpoint = owner["cleanup"]["started_ns"] + owner["cleanup"]["elapsed_ns"]
            require(endpoint <= interval["origin_ns"], "audit owner began before all original learner owners closed")
        report["private_inputs_opened_ns"] = time.monotonic_ns()
        report["private_inputs_read"] = None
        private, sets, registration_sha, references = read_private(closed, plan,
            commitment_reference, private_reference, interval=interval, evidence=evidence, absent=absent)
        report["private_inputs_read"] = True
        registration = private["registration"]
        require(registration["protocol_sha256"] == sha256(protocol_raw).hexdigest(), "private audit changed the frozen protocol")
        require(registration["parent"] == parent_registration(admission), "private audit refers to a different actual installed parent")
        environment = timing_environment(public)
        require(registration["environment"] == environment, "actual host, CPU, ISA, inputs, layout or affinity differs")
        report.update(registration_sha256=registration_sha, environment=environment,
                      check_sets={key: {"sha256": evidence.put(rows), "cases": len(rows)} for key, rows in sets.items()},
                      original_submissions_costs=closed.costs)
        combined = runner.CombinedAdmission(admission, support, plan["study"])
        backend = MCPBackend(combined, journal, root=evidence.root, cell_id=audit_id, public=public)
        baseline = backend.initialize()
        require({"bytes": baseline["final_bytes"], "sha256": baseline["final_sha256"]} == registration["original_artifact"],
                "fresh actual incumbent image differs from the original registration")
        builds = {"retain": baseline}
        report["builds"]["retain"] = evidence.put(baseline)
        for domain in public["admissible_edit_domain"]["variants"][1:]:
            identifier = domain["id"]
            candidate = backend.phase("search", "import complete registered independent Core " + identifier,
                lambda domain=domain: backend.session.import_program(domain["ast"]))
            observed_id, raw = backend._core(candidate)
            require(observed_id == identifier and raw == encoded(domain["ast"]), "fresh MCP import changed a domain member")
            built = backend.build(candidate, baseline["candidate"], identifier)
            built["evaluation"] = backend.evaluate(built)
            builds[identifier] = built
            report["builds"][identifier] = evidence.put(built)
        # Any available learner build is read in full and compared. Missing
        # members were just emitted by the real endpoint; no bytes are invented.
        for identifier in VARIANTS:
            prior = closed.closed_variant(identifier)
            if prior is not None:
                actual = {name: evidence.get(builds[identifier][key]) for name, key in
                          (("program", "program_sha256"), ("object", "object_sha256"), ("final", "final_sha256"))}
                require(all(actual[name] == prior[name] for name in actual),
                        "fresh independent image differs from the closed original learner build")
                report.setdefault("complete_prior_image_origins", {})[identifier] = prior["origins"]
        native = journal.run("verification", "fresh complete four-image oracle and chronological ABBA", lambda:
            observe_domain(backend, builds, private, registration_sha, report["submissions_sha256"], environment))
        report["native_observation"] = native
        checked = {row["id"]: row for row in native["result"]["variants"]}
        require(checked["retain"]["status"] == "passed", "the actual unchanged original failed the independent oracle")
        report["recoveries"]["retain"] = measured_action(backend, "recovery", "retain", baseline,
            lambda: backend.recover(baseline, backend.initial_adoption), report)
        for identifier in VARIANTS[1:]:
            if checked[identifier]["status"] == "refused":
                report["recoveries"][identifier] = {"status": "not_required", "reason": "definitive independent oracle refusal"}
                continue
            require(checked[identifier]["status"] == "passed", "independent domain member is incomplete")
            built = builds[identifier]
            adoption = measured_action(backend, "deployment", identifier, built,
                lambda built=built: backend.adopt(built), report)
            report["recoveries"][identifier] = measured_action(backend, "recovery", identifier, built,
                lambda built=built, adoption=adoption: backend.recover(built, adoption), report)
        within(interval)
        require(timing_environment(public) == environment, "actual timing environment changed during independent audit")
        closed.check_files(); combined.check_parent(); study.check()
        for reference, physical in references:
            raw, current = runner.read_reference(reference)
            require(current == physical, "private input physical identity changed after complete audit")
        within(interval)
        report["status"] = "completed"
        report["complete_terminal_input_readback"] = True
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
        report["status"] = "unknown" if isinstance(error, (PendingOutcome, submissions.UnsettledSubmissions)) else "failed"
        if isinstance(error, KnownRejection):
            report["known_original_public_refusal"] = {"tool": error.tool, "response": error.response}
    finally:
        report["work_end_ns"] = time.monotonic_ns()
        try:
            journal.close(lambda: backend.close() if backend is not None else None)
        except BaseException as error:
            report["cleanup_error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
            report["status"] = "unknown"
        report["costs"] = journal.result()
        report["native_work_ns"] = 0 if backend is None else backend.native_work_ns
        report["native_outcomes_complete"] = True if backend is None else backend.native_outcomes_complete
        report["original_pending_mcp_request"] = None if backend is None else deepcopy(backend.mcp.pending)
        report["original_mcp_wire_calls"] = 0 if backend is None else backend.mcp.wire_calls
        if (report["work_end_ns"] > interval["deadline_ns"] or report["native_work_ns"] > NATIVE_NS
                or not report["costs"]["child_measurement_within_original_budget"]):
            if report["status"] != "unknown":
                report["status"] = "failed"
        if not report["native_outcomes_complete"] or report["original_pending_mcp_request"] is not None:
            report["status"] = "unknown"
        evidence.named("AUDIT-RESULT.json", report)
    return report
