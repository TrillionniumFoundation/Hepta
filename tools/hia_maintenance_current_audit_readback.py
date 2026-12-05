"""Current-profile terminal audit custody without new business authority.

Current F/D/R, app-server and launcher identities are explicit. Whole original
native/ELF/ABI, phase, recovery and file readers remain unchanged and source
pinned; their pure relations operate on actual captured originals. A new
read-only interval never renews the original audit or authorizes private input.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import os
import sys
import time

from tools import hia_maintenance_audit_readback as shared
from tools import hia_maintenance_audit_runner as core
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_submissions as submissions
from tools import hia_maintenance_current_audit as producer
from tools import hia_maintenance_current_audit_runner as audit_runner
from tools import hia_maintenance_current_parent as parent_reader
from tools import hia_maintenance_current_support as support_reader
from tools import hia_maintenance_publication_owner as publication_owner

SCHEMA = "hepta.hia.maintenance-current-terminal-audit-readback.v1"
SUBMISSIONS_SCHEMA = "hepta.hia.maintenance-current-terminal-submissions.v1"
SELF = "tools/hia_maintenance_current_audit_readback.py"
MAX_OBSERVER_NS, BUSINESS_NS = shared.MAX_OBSERVER_NS, shared.BUSINESS_NS
NATIVE_NS, CLEANUP_NS, VARIANTS = shared.NATIVE_NS, shared.CLEANUP_NS, shared.VARIANTS
_TERMINAL, _COSTS = object(), object()
require, integer, same = shared.require, shared.integer, shared.same
UnsettledAudit = shared.UnsettledAudit
observation_interval, json_file, original_file = shared.observation_interval, shared.json_file, shared.original_file
original_origin = shared.original_origin
native_owners, native_costs = shared.native_owners, shared.native_costs
batch_readback, scalar_readback = shared.batch_readback, shared.scalar_readback
retained_native_files, transition_readback = shared.retained_native_files, shared.transition_readback
AUDIT_ORIGINAL_FILES, PUBLICATION_ORIGINAL_FILES = shared.AUDIT_ORIGINAL_FILES, shared.PUBLICATION_ORIGINAL_FILES
SHARED_GIT_BLOBS = {
    "tools/hia_maintenance_audit_readback.py": "2549c0a084f571eaeb5be2358baaf90047e08e53",
    "tools/hia_maintenance_audit_runner.py": "147500fbfbfcdb968ff68ca762ab6082e8fe1c6f",
    "tools/hia_maintenance_publication_owner.py": "86f491c010856b7acf653ea462b77644bbc5fa7d",
}


def source_admission(study):
    producer._source_admission(study)
    modules = ((sys.modules[__name__], SELF), (audit_runner, audit_runner.SELF),
        (shared, shared.SELF), (core, core.SELF),
        (publication_owner, audit_runner.PUBLICATION_OWNER),
        (shared.batch_observer, "tools/hia_maintenance_audit_loaded.py"))
    for module, name in modules:
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                "current terminal reader must use its complete frozen study source")
        runner.source_bytes(study.root, name, study.files[name])
        if name in SHARED_GIT_BLOBS:
            require(study.files[name]["git_blob"] == SHARED_GIT_BLOBS[name],
                    "whole shared original audit reading source changed")


def current_observer(admission, support, observer):
    require(type(admission) is parent_reader.CurrentParentAdmission
            and type(support) is support_reader.SupportedPackage,
            "actual current parent/support readers required")
    parent_reader.source_clock(admission._request["owner_interval"])
    require(same(admission._request["owner_interval"], observer),
            "current physical parent must share this complete original observation interval")


def provider_observations(observed, expected, *, origin_ns, endpoint_ns):
    """Read-only measurements cannot replace original provider work or identity."""
    require(type(observed) is list and len(observed) == len(expected),
            "complete original provider read-only observation inventory required")
    for row, original in zip(observed, expected):
        require(same(submissions.provider_original_binding(row), original),
                "actual observed provider files differ from the original closed submissions")
        interval = row["observed_readback_interval"]
        require(origin_ns <= interval["started_ns"] <= interval["ended_ns"] <= endpoint_ns,
                "provider read-only operation is outside its actual recorded caller")
    return deepcopy(observed)


class TerminalSubmissionReadback(shared.TerminalSubmissionReadback):
    """Distinct terminal type; never accepted by current or historical private gates."""
    def __init__(self, token, **arguments):
        require(token is _TERMINAL and arguments["original_binding"]["schema"] == submissions.SCHEMA,
                "use the current physical terminal submission reader")
        super().__init__(shared._TERMINAL, **arguments)


class TerminalAuditReadback(shared.TerminalAuditReadback):
    """Share byte-only capability accessors; exact type remains current."""
    def __init__(self, token, **arguments):
        require(token is _TERMINAL and arguments["document"]["schema"] == SCHEMA
                and arguments["document"]["binding"]["schema"] == SCHEMA,
                "use the current physical terminal audit reader")
        super().__init__(shared._TERMINAL, **arguments)


def terminal_submissions(plan_path, plan, expected_plan_sha256, task_id, *, study, admission,
                         support, observer, original_audit_interval):
    """Reconstruct the original binding using a new read-only, not business, clock."""
    current_observer(admission, support, observer)
    # This reader currently supports the same physical timing host and boot.
    # It does not silently compare monotonic endpoints across a reboot.
    require(original_audit_interval["boot_id"] == observer["boot_id"],
            "cross-boot historical observation is outside this explicit reader profile")
    readback = submissions.Readback(observer["deadline_ns"])
    raw, reference = readback.observed(Path(plan_path))
    require(sha256(raw).hexdigest() == expected_plan_sha256 and same(runner.strict_json(raw), plan),
            "terminal submission plan differs from the actual original bytes")
    submissions._source_admission(study)
    protocol = runner.protocol_admission(study, plan, parent_reader)
    submissions._parent_request(plan, admission._request,
        readback.read(plan["parent"]["source_selection"]), observer["deadline_ns"])
    parent_binding = admission.check_parent()
    require(sha256(runner.encoded(parent_binding)).hexdigest() == plan["parent"]["binding_sha256"],
            "terminal parent differs from original four submissions")
    support_binding = support.check_files()
    support_raw = readback.read(plan["support"]["manifest"])
    require(runner.encoded(support_binding) == support_raw
            and sha256(support_raw).hexdigest() == plan["support"]["binding_sha256"]
            and support.package_root == Path(plan["support"]["output"]) / "package"
            and support_binding.get("parent_binding_sha256") == plan["parent"]["binding_sha256"]
            and support_binding.get("schema") == support_reader.SCHEMA,
            "terminal support differs from original four submissions")
    combined = runner.CombinedAdmission(admission, support, plan["study"])
    public, rows = submissions.shared._public_rows(plan, task_id, readback)
    readback.verify_file(plan["provider"]["binary"])
    arms = {arm: submissions._arm(rows[arm], plan, study, combined, public, readback) for arm in runner.ARMS}
    require(all(same(arms[arm]["result"]["plan"], reference) for arm in runner.ARMS),
            "original four submissions selected another original plan")
    for arm in arms.values():
        cleanup = arm["owner"]["cleanup"]
        endpoint = integer(cleanup.get("started_ns"), "learner cleanup start") + integer(
            cleanup.get("elapsed_ns"), "learner cleanup duration", maximum=CLEANUP_NS)
        require(endpoint <= original_audit_interval["origin_ns"],
                "original audit began before every original learner owner closed")

    def recheck():
        readback.before()
        current_observer(admission, support, observer)
        submissions._parent_request(plan, admission._request,
            readback.read(plan["parent"]["source_selection"]), observer["deadline_ns"])
        study.check()
        require(same(admission.check_parent(), parent_binding) and same(support.check_files(), support_binding),
                "terminal parent/support physical bytes changed")
        readback.before()

    recheck(); readback.terminal()
    binding = {"schema": submissions.SCHEMA, "plan": reference, "task_id": task_id,
        "audit_commitment_sha256": plan["audit_commitment_sha256"],
        "public_task": rows[runner.ARMS[0]]["public"], "phase": rows[runner.ARMS[0]]["phase"],
        "study": deepcopy(plan["study"]), "parent_binding_sha256": plan["parent"]["binding_sha256"],
        "support_binding_sha256": plan["support"]["binding_sha256"], "provider": deepcopy(plan["provider"]),
        "current_profile": protocol, "timing_boot_id": original_audit_interval["boot_id"],
        "audit_deadline_ns": original_audit_interval["deadline_ns"],
        "arms": {arm: {"cell_id": arms[arm]["cell_id"], "status": arms[arm]["status"],
                        "runner_reference": arms[arm]["runner_reference"]} for arm in runner.ARMS},
        "physical_readback": readback.binding(), "all_four_original_submissions_closed": True,
        "private_inputs_read_by_this_reader": False, "independent_task_label": "UNSETTLED",
        "actual_study_decision_or_benefit_qualified": False, "historical_exec_evidence_inferred": False}
    return TerminalSubmissionReadback(_TERMINAL, public=public, phase=binding["phase"], arms=arms,
        original_binding=binding, readback=readback, recheck=recheck)


def recorded_publisher(attempt, result, ready, *, launch, launch_raw, owner_request_raw, child_start_raw,
                       original_interval, submission_binding, private_reference, private_physical,
                       study, observation_started_ns):
    """Bind complete historical publication, preserving its unsettled endpoints."""
    require(type(attempt) is dict and type(result) is dict and type(ready) is dict,
            "publisher attempt, result and readiness originals are required")
    require(all(same(result.get(key), value) for key, value in attempt.items()),
            "publisher result replaced its permanent original attempt")
    require(attempt.get("schema") == audit_runner.SCHEMA
            and attempt.get("task_id") == launch["task_id"]
            and attempt.get("launch_sha256") == sha256(launch_raw).hexdigest()
            and same(attempt.get("owner_request"), runner.pin(owner_request_raw))
            and same(attempt.get("child_start"), runner.pin(child_start_raw))
            and same(attempt.get("interval"), original_interval)
            and attempt.get("one_permanent_attempt") is True
            and attempt.get("reads_committed_input_only_after_physical_submission_admission") is True,
            "publisher did not bind the original live audit and permanent attempt")
    for field, name in (("publisher_source", audit_runner.SELF), ("common_runner_source", runner.SELF)):
        require(same(attempt.get(field), {key: study.files[name][key] for key in ("bytes", "sha256")}),
                "publisher source differs from the whole frozen study")
    expected_ready = {"schema": "hepta.hia.maintenance-current-private-input-ready.v1", "task_id": launch["task_id"],
        "phase": launch["phase"], "plan_sha256": launch["plan"]["sha256"],
        "submissions_sha256": sha256(runner.encoded(submission_binding)).hexdigest(),
        "audit_commitment_sha256": submission_binding["audit_commitment_sha256"],
        "private_reference": private_reference, "original_deadline_ns": original_interval["deadline_ns"],
        "original_boot_id": original_interval["boot_id"], "ready_ns": ready.get("ready_ns"),
        "private_path_was_absent_before_submission_admission": True}
    require(same(ready, expected_ready), "original readiness does not bind the same four closed submissions")
    ready_ns = integer(ready.get("ready_ns"), "private readiness", original_interval["origin_ns"],
                       original_interval["deadline_ns"])
    started = integer(attempt.get("started_ns"), "publisher original start")
    read_started = integer(result.get("committed_input_read_started_ns"), "committed input start", max(started, ready_ns))
    published = integer(result.get("private_input_published_ns"), "private publication", read_started,
                        original_interval["deadline_ns"])
    ended = integer(result.get("endpoint_ns"), "publisher reported endpoint", published, observation_started_ns)
    require(result.get("status") == "completed" and result.get("committed_input_read") is True
            and result.get("private_input_published") is True and type(result.get("model_calls")) is int
            and result["model_calls"] == 0
            and result.get("physical_submissions_sha256") == sha256(runner.encoded(submission_binding)).hexdigest()
            and same(result.get("complete_private_input"), {key: private_reference[key] for key in ("bytes", "sha256")})
            and same(result.get("private_physical"), private_physical)
            and integer(result.get("outer_observed_wall_ns"), "publisher reported wall") == ended - started
            and same(result.get("publication_timing"), core.publication_timing(started, ended, original_interval)),
            "original publication, complete bytes or reported cost differs")
    provider_observations(result.get("provider_readonly_observations"),
        submission_binding["physical_readback"]["app_server_capabilities"],
        origin_ns=max(started, original_interval["origin_ns"]), endpoint_ns=read_started)
    identity = attempt.get("publisher")
    require(type(identity) is dict and set(identity) == {"pid", "ppid", "start_ticks"},
            "original publisher physical process identity is absent")
    for field in identity:
        integer(identity[field], "publisher " + field, 1 if field == "pid" else 0)
    try:
        current = runner.process_identity(identity["pid"])
    except (FileNotFoundError, ProcessLookupError):
        current = None
    require(current is None or not same(current, identity), "the original publisher process is still alive")
    return {"attempt": deepcopy(attempt), "result": deepcopy(result), "ready": deepcopy(ready),
        "original_process_absence_observed_ns": time.monotonic_ns(),
        "process_absence_is_not_an_exact_original_exit_timestamp": True,
        "reported_interval": {"start_ns": started, "end_ns": ended},
        "full_external_publisher_owner_receipt_required": True,
        "complete_economic_cost_authenticated": False}


def original_audit(output, plan, plan_reference, launch_sha256, study, readback, observer):
    """Full immutable runner/owner/child originals, not summary status alone."""
    launch, launch_ref, launch_raw = json_file(output / "LAUNCH.json", readback, mode=0o400)
    require(launch_ref["sha256"] == launch_sha256 and same(launch.get("plan"), plan_reference),
            "externally selected original audit launch changed")
    self_raw, unused = runner.source_bytes(study.root, audit_runner.SELF, study.files[audit_runner.SELF])
    packet = {"plan": plan_reference["path"], "plan_sha256": plan_reference["sha256"],
              "task_id": launch["task_id"], "output": str(output), "launch_sha256": launch_sha256}
    checked, captured, command = audit_runner.checked_launch(runner, core, plan, packet, self_raw)
    require(captured == launch_raw and same(checked, launch), "original audit launch changed while being read")
    readback.directory(output)
    result, result_ref, unused = json_file(output / "AUDIT-RUNNER-RESULT.json", readback, mode=0o400)
    require(type(result) is dict and result.get("schema") == audit_runner.SCHEMA
            and result.get("status") in {"completed", "failed", "refused"}
            and all(same(result.get(key), launch[key]) for key in ("task_id", "audit_id", "phase", "plan"))
            and result.get("launch_sha256") == launch_sha256 and result.get("launch_error") is None
            and result.get("original_interval_is_not_renewed") is True
            and result.get("automatically_retry_unknown") is False
            and result.get("evidence_authenticated") is False and result.get("whole_study_qualified") is False
            and result.get("qualified_task_label") == "UNSETTLED", "original audit runner is missing or unresolved")
    originals, raw = {}, {}
    snapshots = result.get("originals")
    require(type(snapshots) is dict and set(snapshots) == set(AUDIT_ORIGINAL_FILES),
            "original audit runner output inventory changed")
    for name in AUDIT_ORIGINAL_FILES:
        required = not (name.startswith("PUBLISHER-") or name.startswith("audit/"))
        current, raw[name] = original_file(output / name, readback, required=required)
        original = snapshots[name]
        # The audit launcher may finish before the separate publisher. Never
        # replace its original absent snapshot with a later file and claim it
        # observed that publisher's terminal. The separate publisher owner is
        # read independently below.
        if name.startswith("PUBLISHER-") and original == {"path": str(output / name), "present": False}:
            originals[name] = original
        else:
            require(same(current, original), "an original audit owner/child file changed since terminal readback: " + name)
            originals[name] = current
    documents = {name: None if raw[name] is None else runner.strict_json(raw[name])
                 for name in ("owner.json", "CHILD-RESULT.json", "audit/AUDIT-RESULT.json")}
    audit_runner.terminal_links(runner, launch, launch_raw, command, originals, raw, documents)
    owner, child, audit = (documents[name] for name in ("owner.json", "CHILD-RESULT.json", "audit/AUDIT-RESULT.json"))
    require(core.classify(runner, owner, raw["owner.json.request.json"], child, audit) == result["status"],
            "serialized audit status differs from complete original owner and child")
    request = runner.strict_json(raw["owner.json.request.json"])
    interval = runner.validate_owner_request(request, launch, now_ns=request["started_ns"],
        current_boot=launch["boot_id"], command=command)
    require(interval["boot_id"] == observer["boot_id"], "this terminal reader requires the original timing boot")
    endpoint = integer(owner["cleanup"].get("started_ns"), "audit owner cleanup start", interval["origin_ns"])
    endpoint += integer(owner["cleanup"].get("elapsed_ns"), "audit owner cleanup", maximum=CLEANUP_NS)
    require(endpoint <= observer["origin_ns"], "read-only observation began before the original audit owner closed")
    returned = result.get("original_owner_return")
    require(type(returned) is dict and same({key: value for key, value in returned.items()
            if key not in {"receipt_sha256", "supervisor_returncode"}}, owner)
            and returned.get("receipt_sha256") == sha256(raw["owner.json"]).hexdigest()
            and type(returned.get("supervisor_returncode")) is int and returned["supervisor_returncode"] in (0, 1),
            "actual original supervisor return is absent or changed")
    start = runner.strict_json(raw["CHILD-START.json"])
    require(type(start) is dict and all(same(child.get(key), value) for key, value in start.items())
            and start.get("schema") == audit_runner.SCHEMA and start.get("task_id") == launch["task_id"]
            and start.get("launch_sha256") == launch_sha256
            and same(start.get("owner_request"), runner.pin(raw["owner.json.request.json"]))
            and same(start.get("owner_interval"), interval), "original audit child-start identity differs")
    for field in ("child", "supervisor"):
        identity = start.get(field)
        require(type(identity) is dict and set(identity) == {"pid", "ppid", "start_ticks"}, "original child process identity is absent")
        for key in identity:
            integer(identity[key], "audit " + field + " " + key, 1 if key == "pid" else 0)
    require(start["child"]["pid"] == owner.get("qualification_pid")
            and start["child"]["ppid"] == start["supervisor"]["pid"] == owner.get("supervisor_pid")
            and start["supervisor"]["ppid"] == launch["launcher"]["pid"] == owner.get("parent_pid"),
            "original process ancestry is not the actual supervisor-owned audit")
    integer(start.get("started_ns"), "actual audit child start", interval["origin_ns"], interval["deadline_ns"])
    integer(child.get("endpoint_ns"), "actual audit child endpoint", start["started_ns"], endpoint)
    pre = integer(result.get("pre_owner_admission_wall_ns"), "audit bootstrap cost")
    total = integer(result.get("outer_observed_wall_ns"), "audit original outer wall")
    require(same(result["pre_owner_admission_wall_ns"], launch["pre_owner_admission_wall_ns"])
            and pre + endpoint - interval["origin_ns"] <= total,
            "original audit bootstrap/owner cost was omitted")
    return {"launch": launch, "launch_raw": launch_raw, "launch_reference": launch_ref,
        "result": result, "result_reference": result_ref, "raw": raw, "snapshots": originals,
        "owner": owner, "child": child, "audit": audit, "interval": interval, "owner_end_ns": endpoint,
        "costs": {"complete_original_runner_wall_ns": total, "pre_owner_wall_ns": pre,
            "original_owner_wall_ns": endpoint - interval["origin_ns"],
            "nested_original_wall_is_not_added_again": True, "original_owner_completed": True}}


def parent_registration_readback(admission, readback):
    require(type(admission) is parent_reader.CurrentParentAdmission,
            "actual complete current parent required for private registration")
    binding = admission.check_parent()
    campaign = Path(binding["campaign"])
    acceptance_raw, unused = readback.observed(campaign / "native/acceptance/report.json", maximum=256 << 20, mode=0o600)
    outer_raw, unused = readback.observed(campaign / "report.json", maximum=256 << 20, mode=0o600)
    require(same(runner.pin(acceptance_raw), binding["acceptance_report"])
            and same(runner.pin(outer_raw), binding["outer_report"]), "actual qualified parent report changed")
    acceptance, outer = runner.strict_json(acceptance_raw), runner.strict_json(outer_raw)
    require(acceptance.get("status") == outer.get("status") == "PASS", "actual complete parent has not qualified")
    distribution = acceptance["distribution_inputs"][0]
    compiler, unused = readback.observed(distribution["compiler"], maximum=producer.MAX_RAW)
    checker, unused = readback.observed(Path(distribution["depot"]) / "hia-safe-core-prove", maximum=producer.MAX_RAW)
    require(same(runner.pin(checker), distribution["members"]["hia-safe-core-prove"]), "actual native checker image differs")
    require(same(admission.check_parent(), binding), "complete current F/D/R parent changed")
    return {"hepta_source": binding["sources"]["hepta"]["commit"], "hepta_tree": binding["sources"]["hepta"]["tree"],
        "runtime_source": binding["sources"]["runtime"]["commit"], "runtime_tree": binding["sources"]["runtime"]["tree"],
        "catalog_sha256": binding["catalog"]["sha256"], "package_sha256": distribution["package_sha256"],
        "compiler_sha256": sha256(compiler).hexdigest(), "checker_sha256": sha256(checker).hexdigest(),
        "installation_sha256": sha256(runner.encoded(binding["installed_binding"])).hexdigest(),
        "source_inventory_sha256": outer["complete_source_inventory"]["sha256"],
        "acceptance_sha256": binding["acceptance_report"]["sha256"]}


def publication_terminal(output, originals, binding, study, readback, observer, worker_readback):
    """Read the fresh publication worker's actual fixed-deadline supervisor.

    Worker exit/ECHILD is actual process custody. The outer launcher's final
    serialization/exit remains separately identified: its own serialized
    endpoint is not silently promoted to a physical terminal timestamp.
    """
    terminal, terminal_ref, unused = json_file(output / "PUBLISHER-OWNER-RESULT.json", readback, mode=0o400)
    require(type(terminal) is dict and terminal.get("schema") == audit_runner.SCHEMA
            and terminal.get("status") in {"completed", "failed"}
            and terminal.get("evidence_authenticated") is False and terminal.get("whole_study_qualified") is False
            and terminal.get("automatically_retry_unknown") is False
            and terminal.get("original_absolute_deadline_not_renewed") is True
            and terminal.get("final_receipt_serialization_is_outside_endpoint") is True,
            "original separately owned publication remains unknown")
    raw, documents = {}, {}
    require(type(terminal.get("originals")) is dict and set(terminal["originals"]) == set(PUBLICATION_ORIGINAL_FILES),
            "original publication owner inventory differs")
    for name in PUBLICATION_ORIGINAL_FILES:
        ref, value = original_file(output / name, readback, required=True)
        require(same(ref, terminal["originals"][name]), "original publication terminal file changed: " + name)
        raw[name] = value
        if name.endswith(".json"):
            documents[name] = runner.strict_json(value)
    preparation, publication, worker, attempt = (documents[name] for name in (
        "PUBLISHER-PREPARATION.json", "PUBLISHER-LAUNCH.json", "PUBLISHER-RESULT.json", "PUBLISHER-ATTEMPT.json"))
    launch, interval = originals["launch"], originals["interval"]
    binding_sha = sha256(runner.encoded(binding)).hexdigest()
    require(preparation.get("schema") == audit_runner.SCHEMA and preparation.get("private_stdin_read") is False
            and all(same(terminal.get(key), value) for key, value in preparation.items() if key != "private_stdin_read")
            and all(same(preparation.get(key), launch[key]) for key in ("task_id", "plan", "study", "output"))
            and preparation.get("audit_launch_sha256") == originals["launch_reference"]["sha256"]
            and same(preparation.get("owner_request"), runner.pin(originals["raw"]["owner.json.request.json"]))
            and same(preparation.get("child_start"), runner.pin(originals["raw"]["CHILD-START.json"]))
            and same(preparation.get("original_audit_interval"), interval),
            "original publication preparation did not bind this actual audit")
    for field, name in (("audit_runner_source", audit_runner.SELF), ("common_runner_source", runner.SELF),
                        ("publication_owner_source", audit_runner.PUBLICATION_OWNER)):
        expected = {key: study.files[name][key] for key in ("bytes", "sha256")}
        require(same(preparation.get(field), expected) and same(publication.get(field), expected),
                "original publication code or absolute-deadline adapter changed")
    staged = {**launch["private_reference"], "path": str(output / "publisher-owner/INPUT.json")}
    require(publication.get("schema") == audit_runner.SCHEMA
            and all(same(publication.get(key), launch[key]) for key in ("task_id", "plan", "study", "output"))
            and publication.get("audit_launch_sha256") == originals["launch_reference"]["sha256"]
            and same(publication.get("original_audit_interval"), interval)
            and same(publication.get("staged_input"), staged)
            and same(publication.get("child_environment"), runner.ENVIRONMENT)
            and same(publication.get("launcher"), preparation.get("launcher"))
            and publication.get("physical_submissions_sha256") == terminal.get("physical_submissions_sha256") == binding_sha
            and same(publication.get("ready_record"), terminal.get("ready_record"))
            and same(publication.get("ready_record"), runner.pin(readback.read(
                readback.rows[str(output / "audit/PRIVATE-INPUT-READY.json")]["reference"]))),
            "original publication changed its complete closed submissions or readiness")
    require(raw["publisher-owner/INPUT.json"] == raw["private/INPUT.json"]
            and same(runner.pin(raw["private/INPUT.json"]), {key: staged[key] for key in ("bytes", "sha256")})
            and same(attempt, worker_readback["attempt"]) and same(worker, worker_readback["result"]),
            "complete staged/published input or original worker report differs")
    request_raw = raw["publisher-owner/owner.json.request.json"]
    request = documents["publisher-owner/owner.json.request.json"]
    owned_interval = publication_owner.request_interval(request, interval)
    owner = documents["publisher-owner/owner.json"]
    require(publication_owner.complete_owner(owner, request_raw, interval),
            "original publication lacks complete fixed-deadline owner/ECHILD")
    self_raw, unused = runner.source_bytes(study.root, audit_runner.SELF, study.files[audit_runner.SELF])
    expected_command = audit_runner.publication_command(publication, raw["PUBLISHER-LAUNCH.json"], self_raw)
    require(same(request["command"], expected_command) and request["cwd"] == str(study.root)
            and same(request["env"], runner.ENVIRONMENT)
            and request["parent_pid"] == publication["launcher"]["pid"]
            and request["stdout_path"] == str(output / "publisher-owner/stdout")
            and request["stderr_path"] == str(output / "publisher-owner/stderr")
            and request["receipt_path"] == str(output / "publisher-owner/owner.json"),
            "publication worker did not use the original full source-bound command")
    returned = terminal.get("original_owner_return")
    require(type(returned) is dict and same({key: value for key, value in returned.items()
                if key not in {"receipt_sha256", "supervisor_returncode"}}, owner)
            and returned.get("receipt_sha256") == sha256(raw["publisher-owner/owner.json"]).hexdigest()
            and type(returned.get("supervisor_returncode")) is int and returned["supervisor_returncode"] in (0, 1),
            "publication supervisor's physical wait result differs")
    owned = worker.get("owned_publication")
    require(type(owned) is dict and set(owned) == {"publication_launch_sha256", "request", "owner_interval", "supervisor", "worker"}
            and owned["publication_launch_sha256"] == terminal.get("publication_launch_sha256")
                == sha256(raw["PUBLISHER-LAUNCH.json"]).hexdigest()
            and same(owned["request"], runner.pin(request_raw)) and same(owned["owner_interval"], owned_interval)
            and same(owned["worker"], worker.get("publisher")), "original publication child changed its actual ownership")
    for field in ("worker", "supervisor"):
        require(type(owned[field]) is dict and set(owned[field]) == {"pid", "ppid", "start_ticks"},
                "original publication process identity is incomplete")
        for name, value in owned[field].items():
            integer(value, "publication " + field + " " + name, 1 if name == "pid" else 0)
    require(owned["worker"]["pid"] == owner.get("qualification_pid")
            and owned["worker"]["ppid"] == owned["supervisor"]["pid"] == owner.get("supervisor_pid")
            and owned["supervisor"]["ppid"] == publication["launcher"]["pid"] == owner["parent_pid"],
            "publication worker was not the actually reaped supervisor descendant")
    actual_start = integer(preparation.get("started_ns"), "publication preparation start")
    read_start = integer(terminal.get("private_stdin_read_started_ns"), "actual private stdin start",
                         max(actual_start, worker_readback["ready"]["ready_ns"]), interval["deadline_ns"])
    provider_observations(terminal.get("provider_readonly_observations"),
        binding["physical_readback"]["app_server_capabilities"],
        origin_ns=max(actual_start, interval["origin_ns"]), endpoint_ns=read_start)
    created = integer(publication.get("created_ns"), "publication launch creation", read_start, request["started_ns"])
    require(same(publication.get("private_stdin_read_started_ns"), read_start)
            and terminal.get("private_stdin_read") is True
            and same(terminal.get("complete_private_input"), runner.pin(raw["publisher-owner/INPUT.json"]))
            and integer(publication.get("pre_owner_observed_wall_ns"), "publication preparation wall")
                >= created - actual_start, "publisher stdin was not read after complete physical readiness")
    worker_end = integer(worker.get("endpoint_ns"), "publication worker endpoint", request["started_ns"])
    owner_end = owner["cleanup"]["started_ns"] + owner["cleanup"]["elapsed_ns"]
    end = integer(terminal.get("endpoint_ns"), "publication outer reported endpoint", owner_end, observer["origin_ns"])
    require(worker_end <= owner_end and same(terminal.get("worker_result"), runner.pin(raw["PUBLISHER-RESULT.json"]))
            and integer(terminal.get("outer_observed_wall_ns"), "publication complete reported wall") == end - actual_start
            and same(terminal.get("publication_timing"), core.publication_timing(actual_start, end, interval)),
            "publication actual worker/owner/outer cost or terminal linkage differs")
    if terminal["status"] == "completed":
        require(owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner.get("returncode")) is int
                and owner["returncode"] == 0 and returned["supervisor_returncode"] == 0
                and owner.get("exit_observed_before_deadline") is True and owner.get("timed_out") is False
                and worker.get("status") == "completed" and worker.get("committed_input_read") is True
                and terminal.get("private_input_published") is True,
                "completed publication did not finish its original owned operation")
    identity = preparation["launcher"]
    require(type(identity) is dict and set(identity) == {"pid", "ppid", "start_ticks"}, "original publisher launcher identity")
    for name, value in identity.items(): integer(value, "publisher launcher " + name, 1 if name == "pid" else 0)
    try:
        current = runner.process_identity(identity["pid"])
    except (FileNotFoundError, ProcessLookupError):
        current = None
    require(current is None or not same(current, identity), "the original external publication launcher is still alive")
    # Compute overlap against the observed actual audit owner end, never the
    # allowed deadline. No nested wall is subtracted by a boolean assertion.
    audit_start, audit_end = interval["origin_ns"], originals["owner_end_ns"]
    overlap = max(0, min(end, audit_end) - max(actual_start, audit_start))
    return {"original_terminal": terminal, "terminal_reference": terminal_ref, "owner": owner,
        "request": request, "worker": worker, "worker_terminal_and_descendants_closed": True,
        "owner_end_ns": owner_end, "reported_outer_interval": {"start_ns": actual_start, "end_ns": end},
        "observed_audit_owner_overlap_ns": overlap, "reported_outer_nonoverlap_ns": end - actual_start - overlap,
        "outer_launcher_absence_observed_ns": time.monotonic_ns(),
        "outer_final_serialization_and_exit_time_not_present_in_self_report": True,
        "complete_economic_cost_requires_external_launcher_endpoint": True}


def read_audit(plan_path, expected_plan_sha256, task_id, expected_launch_sha256, *, admission, support, observer_interval):
    """Read original terminal evidence in a new, explicitly read-only interval.

    The trusted external caller pins the original launch, the complete study
    and this reader. This API never creates private-gate capability, starts a
    business request, executes a candidate or self-authenticates judge JSON.
    """
    started, partial = time.monotonic_ns(), {}
    try:
        observer = observation_interval(observer_interval)
        current_observer(admission, support, observer)
        runner.digest(expected_launch_sha256, "externally pinned original audit launch")
        readback = submissions.Readback(observer["deadline_ns"])
        plan_path = runner.physical_path(str(plan_path), "original frozen plan")
        plan_raw, plan_reference = readback.observed(plan_path)
        plan = runner.validate_plan(plan_raw, expected_plan_sha256)
        study = runner.Study(plan["study"])
        source_admission(study)
        protocol_binding = runner.protocol_admission(study, plan, parent_reader)
        readback.verify_file(plan["provider"]["binary"])
        submissions._parent_request(plan, admission._request,
            readback.read(plan["parent"]["source_selection"]), observer["deadline_ns"])
        output = core.output_path(runner, plan, task_id)
        originals = original_audit(output, plan, plan_reference, expected_launch_sha256, study, readback, observer)
        require(originals["launch"]["task_id"] == task_id, "original audit selected another task")
        partial["original_runner_costs"] = originals["costs"]
        terminal = terminal_submissions(plan_path, plan, expected_plan_sha256, task_id, study=study,
            admission=admission, support=support, observer=observer, original_audit_interval=originals["interval"])
        public, binding = producer.public_task(terminal.public), terminal.original_binding
        partial["original_submissions_costs"] = terminal.costs
        preparation = runner.preparation(plan, readback)
        for arm in terminal.arms.values():
            recorded = arm["child"].get("shared_preparation")
            require(recorded is None and arm["status"] == "failed" or same(recorded, preparation),
                    "original learner changed its shared preparation receipts or costs")
        partial["shared_preparation"] = preparation
        combined = runner.CombinedAdmission(admission, support, plan["study"])
        audit, original_interval = originals["audit"], originals["interval"]
        document = {"schema": SCHEMA, "public": public, "phase": terminal.phase,
            "original_status": originals["result"]["status"], "audit": deepcopy(audit),
            "submissions": {"binding": binding, "arms": terminal.arms}, "registration": None, "check_sets": None,
            "native": [], "transitions": [], "publisher": None, "physical_receipts_complete": False,
            "qualified_task_label": "UNSETTLED", "evidence_authenticated": False,
            "shared_preparation": preparation,
            "costs": {"learners": terminal.costs, "audit": originals["costs"], "publisher": None,
                      "shared_preparation": preparation}}
        object_inventory = {}
        if audit is not None:
            origin = runner.strict_json(originals["raw"]["audit/CELL-ORIGIN.json"])
            original_origin(origin, originals["launch"], original_interval)
            require(type(audit["model_calls"]) is int and audit["model_calls"] == 0
                    and type(audit.get("additional_learner_attempts")) is int and audit["additional_learner_attempts"] == 0
                    and audit.get("evidence_authenticated") is False and audit.get("whole_study_qualified") is False
                    and audit.get("qualified_task_label") == "UNSETTLED"
                    and audit.get("native_outcomes_complete") is True and audit.get("original_pending_mcp_request") is None,
                    "original independent audit has model work, unknown effects or unearned authority")
            root = output / "audit"
            names = readback.directory(root)
            objects = submissions.shared.Objects(root, readback)
            object_inventory.update(objects.inventory)
            costs = audit["costs"]
            require(costs.get("scope") == "independent_audit" and costs.get("cohort") is None
                    and integer(costs.get("known_model_tokens"), "audit model usage") == 0
                    and integer(costs.get("original_deadline_ns"), "audit original cost deadline") == original_interval["deadline_ns"],
                    "independent audit changed scope, cohort or original cost interval")
            events = submissions.shared._phase_ledger({"cell_id": audit["audit_id"], "costs": costs}, objects, origin)
            require(all(row["phase"] != "model" for row in events)
                    and original_interval["origin_ns"] + costs["measured_wall_ns"] <= originals["owner_end_ns"],
                    "original audit phase is outside its observed owner")
            protocol = submissions.shared._mcp_journal(root, audit, origin, combined, readback)
            require(protocol["wire_calls"] <= 192, "original audit exceeded its registered MCP call budget")
            native = native_owners(root, names, objects, original_interval, combined, study, originals["child"], audit, observer)
            document["native"] = {"original_owners": native, "batch": None, "uses": []}
            document["phase_receipts"], document["mcp"] = events, protocol
            document["costs"]["audit"].update(contiguous_phase_wall_ns=costs["measured_wall_ns"], known_model_tokens=0,
                native=native_costs(audit, events, objects, native))
            all_files = submissions.shared._ordinary_output_tree(root, readback)
            if audit.get("all_four_original_submissions_closed") is True:
                provider_observations(audit.get("submission_provider_observations"),
                    binding["physical_readback"]["app_server_capabilities"],
                    origin_ns=original_interval["origin_ns"], endpoint_ns=originals["child"]["endpoint_ns"])
                require(objects.raw(audit["submissions_sha256"]) == runner.encoded(binding),
                        "original private audit did not bind these actual four submissions")
                require(same(audit.get("original_submissions_costs", terminal.costs), terminal.costs),
                        "original audit changed or omitted a settled learner's costs")
            else:
                require(audit["status"] == "failed" and not native and protocol["wire_calls"] == 0,
                        "private/native work preceded all four closed submissions")
            if audit.get("private_inputs_read") is True:
                launch = originals["launch"]
                manifest_raw = readback.read(launch["commitment_reference"])
                commitment = producer.checked_commitment(manifest_raw, plan["audit_commitment_sha256"], plan)
                selected = [row for row in commitment["tasks"] if row["task_id"] == task_id]
                require(len(selected) == 1 and selected[0]["phase"] == terminal.phase, "private commitment changed original task")
                private_raw = readback.read(launch["private_reference"])
                private, sets = producer.checked_private(private_raw, selected[0], commitment, public)
                registration = private["registration"]
                require(registration["protocol_sha256"] == study.files[runner.PROTOCOL]["sha256"]
                        and same(registration["parent"], parent_registration_readback(admission, readback)),
                        "private registration differs from the actual complete source and installed parent")
                environment = producer.timing_environment(public)
                require(same(registration["environment"], environment) and same(audit.get("environment"), environment),
                        "post-run reader is not on the same physical timing host/boot/ISA/CPU/layout")
                require(objects.raw(plan["audit_commitment_sha256"]) == manifest_raw
                        and objects.raw(sha256(private_raw).hexdigest()) == private_raw
                        and objects.raw(audit["registration_sha256"]) == runner.encoded(registration)
                        and same(audit.get("check_sets"), {name: {"sha256": sha256(runner.encoded(rows)).hexdigest(), "cases": len(rows)}
                                                           for name, rows in sets.items()}),
                        "original audit did not retain its complete committed private inputs and check sets")
                for rows in sets.values():
                    key = sha256(runner.encoded(rows)).hexdigest()
                    require(objects.raw(key) == runner.encoded(rows), "complete private check set object is absent")
                document["registration"], document["check_sets"] = registration, sets
                builds = {name: submissions.shared._build(key, objects, public) for name, key in audit.get("builds", {}).items()}
                require(all(name in VARIANTS and row["variant_id"] == name for name, row in builds.items()),
                        "actual audit build escaped the complete public domain")
                if audit["status"] == "completed":
                    require(set(builds) == set(VARIANTS) and audit.get("complete_terminal_input_readback") is True,
                            "complete audit did not finish every domain member and original input reread")
                document["builds"] = builds
                for outcome in native:
                    if outcome["observation"] is None:
                        require(audit["status"] == "failed", "completed native operation omitted its actual result")
                        continue
                    if outcome["directory"] == "independent-loaded":
                        document["native"]["batch"] = batch_readback(outcome, objects, audit, builds, public, private, environment, support)
                    elif outcome["observation"].get("status") in {"passed", "incorrect"}:
                        document["native"]["uses"].append(scalar_readback(outcome, objects, public, builds, support, environment,
                            complete=audit["status"] == "completed"))
                retained_native_files(audit, objects, native)
                document["transitions"] = transition_readback(audit, objects, protocol, builds,
                    document["native"]["uses"], original_interval)
                if audit["status"] == "completed":
                    require(document["native"]["batch"] is not None, "completed audit has no original independent comparison")
                ready, unused, unused_raw = json_file(root / "PRIVATE-INPUT-READY.json", readback, named=True, mode=0o400)
                attempt, unused, unused_raw = json_file(output / "PUBLISHER-ATTEMPT.json", readback, mode=0o400)
                published, unused, unused_raw = json_file(output / "PUBLISHER-RESULT.json", readback, mode=0o400)
                document["publisher"] = recorded_publisher(attempt, published, ready,
                    launch=launch, launch_raw=originals["launch_raw"], owner_request_raw=originals["raw"]["owner.json.request.json"],
                    child_start_raw=originals["raw"]["CHILD-START.json"], original_interval=original_interval,
                    submission_binding=binding, private_reference=launch["private_reference"],
                    private_physical=readback.rows[launch["private_reference"]["path"]]["physical"], study=study,
                    observation_started_ns=observer["origin_ns"])
                publication = publication_terminal(output, originals, binding, study, readback, observer, document["publisher"])
                document["publisher"]["actual_owned_terminal"] = publication
                document["costs"]["publisher"] = publication
                document["physical_receipts_complete"] = (audit["status"] == "completed"
                    and publication["original_terminal"]["status"] == "completed")
                document["complete_economic_cost_requires_external_launcher_endpoint"] = True
            else:
                require(audit["status"] == "failed", "completed audit never read its committed private inputs")
                document["private_work_incomplete"] = True
        else:
            require(originals["result"]["status"] == "refused", "audit result is missing after possible work")
            document["producer_admission_refused"] = True

        def recheck():
            readback.before()
            current_observer(admission, support, observer)
            require(runner.boot_id() == observer["boot_id"], "read-only observer changed its timing boot")
            terminal.check_files(); combined.check_parent(); study.check()
            readback.before()

        recheck(); readback.terminal()
        document["binding"] = {"schema": SCHEMA, "plan": plan_reference, "task_id": task_id, "phase": terminal.phase,
            "original_audit_launch": originals["launch_reference"], "original_audit_runner": originals["result_reference"],
            "original_audit_interval": original_interval, "study": deepcopy(plan["study"]),
            "current_profile": protocol_binding,
            "complete_F_D_R_source_selection": deepcopy(plan["parent"]["source_selection"]),
            "parent_binding_sha256": plan["parent"]["binding_sha256"], "support_binding_sha256": plan["support"]["binding_sha256"],
            "shared_preparation": deepcopy(plan["shared_preparation"]),
            "submissions_sha256": sha256(runner.encoded(binding)).hexdigest(),
            "physical_readback": readback.binding(), "new_business_or_private_gate_authority": False,
            "original_business_interval_renewed": False, "qualified_task_label": "UNSETTLED"}
        # Include nested observer objects in the only full-byte capability.
        references = {path: row["reference"] for path, row in terminal._readback.rows.items()}
        for path, row in readback.rows.items():
            require(path not in references or same(references[path], row["reference"]),
                    "audit and four-submission original byte references disagree")
            references[path] = row["reference"]
        for path, reference in references.items():
            if Path(path).parent.name == "objects" and Path(path).name == reference["sha256"]:
                previous = object_inventory.get(reference["sha256"])
                require(previous is None or same({key: previous[key] for key in ("bytes", "sha256")},
                    {key: reference[key] for key in ("bytes", "sha256")}), "one original object has different complete extents")
                object_inventory[reference["sha256"]] = reference
        ended = time.monotonic_ns()
        require(ended < observer["deadline_ns"], "read-only observation exceeded its own bounded interval")
        return TerminalAuditReadback(_TERMINAL, document=document, original_objects=object_inventory,
            original_refs=references, readback=readback, recheck=recheck, observer=observer,
            submission_readback=terminal._readback,
            measurements=[{"operation": "initial_complete_original_readback", "start_ns": started,
                "end_ns": ended, "wall_ns": ended - started, "complete": True}])
    except BaseException as error:
        partial["readonly_observation"] = {"start_ns": started, "end_ns": time.monotonic_ns(),
            "new_business_work": False, "original_business_interval_renewed": False}
        if isinstance(error, (KeyboardInterrupt, SystemExit)):
            raise
        if isinstance(error, UnsettledAudit):
            error.partial.update(deepcopy(partial))
            raise
        raise UnsettledAudit("original physical readback did not close: " + str(error), partial=partial) from error

_COST_SCHEMA = "hepta.hia.maintenance-current-task-cost-readback.v1"
_PrefixObjects, _cost_snapshot, _prefix_phase = shared._PrefixObjects, shared._cost_snapshot, shared._prefix_phase


def frozen_child_environment(plan, readback):
    selected = plan["provider"]
    reference = selected["normal_environment"]
    normal = runner.canonical(readback.read(reference), reference["sha256"], "original normal environment")
    runner.shape(normal, {"schema", "variables", "cli_identity", "version_observation_sha256", "source_job"},
                 "original normal environment")
    variables = normal["variables"]
    require(normal["schema"] == "hepta.hia.maintenance-normal-client-environment.v1"
            and type(variables) is dict and {"PATH", "HOME"} <= variables.keys() <=
                {"PATH", "HOME", "CODEX_HOME", "LANG", "LC_ALL", "XDG_CONFIG_HOME", "TMPDIR"}
            and all(type(value) is str and value and "\0" not in value for value in variables.values())
            and same(normal["cli_identity"], {key: selected["binary"][key] for key in ("path", "bytes", "sha256")})
            and normal["version_observation_sha256"] == selected["version_observation"]["sha256"]
            and type(normal["source_job"]) in (str, dict) and normal["source_job"],
            "original caller environment differs from the frozen current profile")
    return {**variables, "PYTHONDONTWRITEBYTECODE": "1"}


def prefix_provider_parent(output, request_raw, readback):
    """No reported provider PID substitutes for the actual original outer owner."""
    owner, reference, unused = json_file(output / "owner.json", readback, named=True, mode=0o600)
    request = runner.strict_json(request_raw)
    require(runner.complete_owner(owner, request_raw)
            and owner.get("parent_pid") == request["parent_pid"]
            and owner.get("status") in {"OWNED_PROCESS_COMPLETED", "QUALIFICATION_FAILED", "QUALIFICATION_TIMEOUT"},
            "known provider prefix requires the complete original outer owner")
    pid = integer(owner.get("qualification_pid"), "actual original learner child", 1)
    starts = [row for row in owner.get("events", []) if row.get("kind") == "qualification_started"]
    ends = [row for row in owner.get("events", []) if row.get("kind") == "qualification_exit_observed"]
    require(len(starts) == len(ends) == 1 and starts[0].get("pid") == ends[0].get("pid") == pid
            and request["started_ns"] <= integer(starts[0].get("monotonic_ns"), "original child start")
            <= integer(ends[0].get("monotonic_ns"), "original child exit")
            <= owner["cleanup"]["started_ns"] + owner["cleanup"]["elapsed_ns"],
            "original learner child lifetime is not physically terminal")
    return pid, reference


class TaskCostReadback(shared.TaskCostReadback):
    """Current cost-only authority remains outside every private and judge gate."""
    def __init__(self, token, **arguments):
        require(token is _COSTS and arguments["document"]["binding"]["schema"] == _COST_SCHEMA,
                "use the current physical cost-only reader")
        super().__init__(shared._COSTS, **arguments)


def _prefix_provider(root, row, plan, public, grammar, origin, event, number, charged, objects, calibration, *, study, provider_parent_pid, interpreter):
    """Authorize one settled current six-counter turn, never an active stream."""
    actual = event["output"]
    require(type(actual) is dict and actual.get("provider_process_and_usage_settled") is True
        and event["error"] is None and event["status"] in {"completed", "rejected", "failed"},
        "in-flight provider phase cannot grant known usage")
    objects.readback.verify_file(plan["provider"]["binary"])
    key = sha256(runner.encoded(actual)).hexdigest()
    require(objects.raw(key) == runner.encoded(actual), "original provider receipt object is missing")
    turn = {"index": number, "receipt_sha256": key, "receipt": actual}
    count = runner.calibration_turn(root, turn, number, public, grammar, plan, submissions.prompt, objects.readback,
        study=study, original_interval={key: origin[key] for key in ("origin_ns", "deadline_ns", "boot_id")},
        provider_parent_pid=provider_parent_pid, interpreter=interpreter,
        read_deadline_ns=objects.readback.deadline_ns,
        settled_failure=actual.get("status") == "failed", expected_calibration=calibration)
    request = objects.document(actual["request_sha256"])
    costs = request["original_budget_and_observed_costs"]
    require(type(costs) is dict and same(costs.get("original"), {"wall_ns": BUSINESS_NS, "model_tokens": 32768})
        and integer(costs.get("observed_known_model_tokens"), "prefix observed tokens") == charged
        and costs.get("model_usage_complete") is True
        and integer(costs.get("remaining_tokens"), "prefix remaining tokens") == max(0, 32768 - charged)
        == actual["remaining_tokens"] and type(event["model_tokens"]) is int and event["model_tokens"] == count,
        "original settled prefix concealed or reset provider tokens")
    wall = integer(costs.get("observed_wall_ns"), "prefix prompt wall")
    left = integer(costs.get("remaining_wall_ns"), "prefix prompt remainder", 1)
    sampled = origin["deadline_ns"] - actual["remaining_wall_ns"] - origin["origin_ns"]
    require(wall + left == BUSINESS_NS and event["start_offset_ns"] <= wall <= sampled
        <= event["operation_start_offset_ns"], "original prefix provider used another monotonic allowance")
    return {"index": number, "receipt_sha256": key, "request_sha256": actual["request_sha256"],
        "charged_model_tokens": count, "receipt": deepcopy(actual),
        "timing_host_observed_end_ns": origin["origin_ns"] + event["end_offset_ns"],
        "endpoint_source": {"phase_receipt_sha256": sha256(runner.encoded(event)).hexdigest(),
                            "field": "original origin_ns plus model phase end_offset_ns"}}


def _cost_prefix(row, plan, plan_reference, study, public, readback, snapshots, original_error):
    output = Path(plan["output_root"]) / row["id"]
    result = {"cell_id": row["id"], "arm": row["arm"], "phase": row["phase"],
        "original_request_sha256": None, "closed": False, "original": None,
        "captured_prefix": {"originals": {}, "phases": [], "volatile_snapshots": []},
        "known_completed_turns": [], "known_model_tokens": None, "model_usage_complete": False,
        "missing_obligations": ["full original arm closure: " + type(original_error).__name__ + ": " + str(original_error)[:1024]],
        "costs": {"complete_original_runner_wall_ns": None, "known_phase_wall_ns": None,
                  "known_model_tokens": None, "model_usage_complete": False, "billed_cost": None}}
    prefix = result["captured_prefix"]
    for name in ("RUNNER-RESULT.json", "owner.json", "owner.json.stdout.log", "owner.json.stderr.log",
                 "child.stdout", "child.stderr", "CHILD-ADMISSION.jsonl", "CHILD-RESULT.json", "cell/CELL-RESULT.json"):
        readback.before()
        prefix["volatile_snapshots"].append(_cost_snapshot(output / name, snapshots))
    try:
        launch, launch_reference, launch_raw = json_file(output / "LAUNCH.json", readback, mode=0o400)
        require(type(launch) is dict and launch.get("schema") == runner.SCHEMA
            and all(same(launch.get(key), value) for key, value in {
                "cell_id": row["id"], "arm": row["arm"], "phase": row["phase"], "public_task": row["public"],
                "study": plan["study"], "provider": plan["provider"], "output": str(output),
                "plan": plan_reference, "boot_id": runner.boot_id(), "child_environment": frozen_child_environment(plan, readback)}.items()),
            "cost prefix selected a foreign original permanent intent")
        prefix["originals"]["LAUNCH.json"] = launch_reference
        request_raw, request_ref = readback.observed(output / "owner.json.request.json", maximum=262144, mode=0o600)
        result["original_request_sha256"] = request_ref["sha256"]
        prefix["originals"]["owner.json.request.json"] = request_ref
        request = runner.strict_json(request_raw)
        packet = {"plan": plan_reference["path"], "plan_sha256": plan_reference["sha256"], "cell_id": row["id"],
                  "output": str(output), "launch_sha256": launch_reference["sha256"]}
        source, unused = runner.source_bytes(study.root, runner.SELF, study.files[runner.SELF])
        command = [sys.executable, "-I", "-B", "-c", runner.bootstrap(source, packet, study.root / runner.SELF)]
        interval = runner.validate_owner_request(request, launch, now_ns=request["started_ns"],
            current_boot=runner.boot_id(), command=command)
        prefix["original_owner_interval"] = interval
        prefix["request_binding_verified"] = True
        origin, origin_ref, unused = json_file(output / "cell/CELL-ORIGIN.json", readback, named=True, mode=0o400)
        expected = {"schema": "hepta.hia.maintenance-cell-origin.v3", "cell_id": row["id"], "arm": row["arm"],
            "scope": "learner", "cohort": row["phase"], "task_id": public["id"], **interval,
            "budget": {"wall_ns": BUSINESS_NS, "model_tokens": 32768}}
        require(same(origin, expected), "original cost prefix origin differs from its source-bound request")
        prefix["originals"]["cell/CELL-ORIGIN.json"] = origin_ref
        root = output / "cell"
        objects = _PrefixObjects(root, readback)
        grammar = readback.read(plan["grammar"]).decode("utf-8", "strict")
        calibration = None
        cursor = charged = model_number = 0
        prefix["phase_prefix_complete"] = False
        for number in range(1024):
            readback.before()
            if not os.path.lexists(root / ("event." + str(number).zfill(4) + ".intent.json")):
                break
            before_rows, before_directories = deepcopy(readback.rows), deepcopy(readback.directories)
            try:
                phase = _prefix_phase(root, number, row["id"], origin, cursor, objects)
            except (OSError, ValueError, TypeError, KeyError, UnicodeError):
                readback.rows, readback.directories = before_rows, before_directories
                raise
            prefix["phases"].append(phase)
            event = phase["result"]
            if phase["intent"]["phase"] == "model":
                require(model_number < 3, "original prefix exceeded three model attempts")
                for filename in ("driver-request.json", "post-configuration-wire.jsonl",
                                 "native/owner.json.request.json", "native/owner.json",
                                 "native/stdout", "native/stderr"):
                    prefix["volatile_snapshots"].append(_cost_snapshot(
                        root / ("provider." + str(model_number + 1)) / filename,
                        snapshots, maximum=16 << 20))
            if event is None:
                result["missing_obligations"].append("original phase " + str(number) + " remains pending")
                break
            cursor = event["end_offset_ns"]
            result["costs"]["known_phase_wall_ns"] = cursor
            if event["phase"] == "model":
                model_number += 1
                require(model_number <= 3, "original prefix exceeded three model attempts")
                before_rows, before_directories = deepcopy(readback.rows), deepcopy(readback.directories)
                before_streamed = set(readback._streamed)
                before_providers = len(readback._providers)
                try:
                    parent_pid, parent_reference = prefix_provider_parent(output, request_raw, readback)
                    prefix["provider_parent_owner_reference"] = parent_reference
                    if calibration is None:
                        if row["phase"] == "heldout":
                            calibration, prefix["calibration_binding"] = runner.calibrations(
                                row["calibration"], row["arm"], plan, submissions.prompt, readback,
                                study=study, read_deadline_ns=readback.deadline_ns)
                        else:
                            require(row["calibration"] == [], "calibration prefix received foreign feedback")
                            calibration, prefix["calibration_binding"] = [], []
                    turn = _prefix_provider(root, row, plan, public, grammar, origin, event,
                        model_number, charged, objects, calibration, study=study,
                        provider_parent_pid=parent_pid, interpreter=command[0])
                except (OSError, ValueError, TypeError, KeyError, UnicodeError):
                    # A claimed-settled but still growing app-server stream
                    # must not become immutable authority after a failed read.
                    readback.rows, readback.directories = before_rows, before_directories
                    readback._streamed = before_streamed
                    del readback._providers[before_providers:]
                    raise
                charged += turn["charged_model_tokens"]
                result["known_completed_turns"].append(turn)
                result["known_model_tokens"] = result["costs"]["known_model_tokens"] = charged
        else:
            raise UnsettledAudit("bounded cost prefix exceeded 1024 phase records")
        prefix["complete_objects"] = deepcopy(objects.inventory)
        # Even a complete phase prefix does not imply owner/ECHILD, future
        # provider EOF, all native effects, or complete total cell cost.
        result["missing_obligations"].append("original process, complete usage and all effects remain uncertified")
    except (OSError, ValueError, TypeError, KeyError, UnicodeError) as error:
        result["missing_obligations"].append(type(error).__name__ + ": " + str(error)[:1024])
    return result


def read_task_costs(plan_path, expected_plan_sha256, task_id, *, admission, support, observer_interval):
    """Retain each original arm independently, without opening private inputs."""
    started = time.monotonic_ns()
    observer = observation_interval(observer_interval)
    current_observer(admission, support, observer)
    rb = submissions.Readback(observer["deadline_ns"])
    raw, plan_reference = rb.observed(runner.physical_path(str(plan_path), "original cost plan"))
    plan = runner.validate_plan(raw, expected_plan_sha256)
    study = runner.Study(plan["study"])
    source_admission(study)
    protocol_binding = runner.protocol_admission(study, plan, parent_reader)
    rb.verify_file(plan["provider"]["binary"])
    submissions._parent_request(plan, admission._request,
        rb.read(plan["parent"]["source_selection"]), observer["deadline_ns"])
    parent_binding, support_binding = admission.check_parent(), support.check_files()
    require(sha256(runner.encoded(parent_binding)).hexdigest() == plan["parent"]["binding_sha256"]
        and runner.encoded(support_binding) == rb.read(plan["support"]["manifest"])
        and sha256(runner.encoded(support_binding)).hexdigest() == plan["support"]["binding_sha256"]
        and support.package_root == Path(plan["support"]["output"]) / "package"
        and support_binding.get("parent_binding_sha256") == plan["parent"]["binding_sha256"],
        "cost parent/support full physical binding differs")
    combined = runner.CombinedAdmission(admission, support, plan["study"])
    public, rows = submissions.shared._public_rows(plan, task_id, rb)
    environment = producer.timing_environment(public)
    clock = {"kind": "linux-monotonic-ns", **{key: environment[key] for key in ("host_sha256", "boot_sha256")}}
    preparation = runner.preparation(plan, rb)
    arms, readbacks, snapshots = {}, [rb], {}
    for arm in runner.ARMS:
        selected = submissions.Readback(observer["deadline_ns"])
        try:
            original = submissions._arm(rows[arm], plan, study, combined, public, selected)
            require(same(original["result"]["plan"], plan_reference), "original cost arm selected another plan")
            recorded = original["child"].get("shared_preparation")
            require(recorded is None and original["status"] == "failed" or same(recorded, preparation),
                    "original cost arm changed its shared preparation")
            selected.terminal()
            request_sha = original["result"]["originals"]["owner.json.request.json"]["sha256"]
            arms[arm] = {"cell_id": rows[arm]["id"], "arm": arm, "phase": rows[arm]["phase"],
                "original_request_sha256": request_sha, "closed": True, "original": original,
                "captured_prefix": None, "known_completed_turns": deepcopy(original["provider_receipts"]),
                "known_model_tokens": original["costs"]["known_model_tokens"], "model_usage_complete": True,
                "costs": deepcopy(original["costs"]), "missing_obligations": []}
        except (OSError, ValueError, TypeError, KeyError, UnicodeError) as error:
            # Do not keep failed _arm directory snapshots: an unfinished arm
            # can legitimately append new files while the other three remain
            # closed. Only complete immutable prefix records join this reader.
            selected = submissions.Readback(observer["deadline_ns"])
            arms[arm] = _cost_prefix(rows[arm], plan, plan_reference, study, public, selected, snapshots, error)
            selected.terminal()
        readbacks.append(selected)

    def recheck():
        rb.before()
        current_observer(admission, support, observer)
        require(runner.boot_id() == observer["boot_id"], "read-only cost timing boot changed")
        submissions._parent_request(plan, admission._request,
            rb.read(plan["parent"]["source_selection"]), observer["deadline_ns"])
        study.check()
        require(same(admission.check_parent(), parent_binding) and same(support.check_files(), support_binding),
                "original cost parent/support changed")
        current = producer.timing_environment(public)
        require(all(current[key] == environment[key] for key in ("host_sha256", "boot_sha256")),
                "read-only cost host or boot changed")
        rb.before()

    recheck()
    for selected in readbacks: selected.terminal()
    binding = {"schema": _COST_SCHEMA, "plan": plan_reference,
        "task_id": task_id, "phase": rows[runner.ARMS[0]]["phase"], "study": deepcopy(plan["study"]), "clock": clock,
        "parent_binding_sha256": plan["parent"]["binding_sha256"], "support_binding_sha256": plan["support"]["binding_sha256"],
        "provider": deepcopy(plan["provider"]), "current_profile": protocol_binding,
        "complete_F_D_R_source_selection": deepcopy(plan["parent"]["source_selection"]), "public_task": rows[runner.ARMS[0]]["public"],
        "shared_preparation": deepcopy(plan["shared_preparation"]),
        "arms": {arm: {key: deepcopy(arms[arm][key]) for key in
                       ("cell_id", "arm", "phase", "original_request_sha256", "closed")} for arm in runner.ARMS},
        "physical_readbacks": [selected.binding() for selected in readbacks],
        "volatile_snapshot_inventory": [deepcopy(ref) for ref, unused in snapshots.values()],
        "volatile_snapshots_are_not_immutable_or_settled": True,
        "private_inputs_read_by_this_reader": False, "new_business_or_private_gate_authority": False,
        "original_business_interval_renewed": False, "qualified_task_label": "UNSETTLED"}
    ended = time.monotonic_ns()
    require(ended < observer["deadline_ns"], "cost observation exceeded its separate read-only interval")
    return TaskCostReadback(_COSTS, document={"binding": binding, "public": public, "phase": binding["phase"],
        "arms": arms, "preparation": preparation, "costs": {"learners": {arm: arms[arm]["costs"] for arm in runner.ARMS},
            "shared_preparation": preparation,
            "provider_readonly_observations": [row for selected in readbacks for row in selected.provider_observations()],
            "all_original_arms_closed": all(row["closed"] for row in arms.values())}},
        readbacks=readbacks, recheck=recheck, observer=observer, snapshots=snapshots,
        measurements=[{"operation": "independent_original_task_cost_readback", "start_ns": started,
                       "end_ns": ended, "wall_ns": ended - started, "complete": True}])
