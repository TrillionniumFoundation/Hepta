"""One original-budget independent audit after four physical submissions close.

The learner plan commits only a digest of the judge's private manifest. No
private bytes are opened until the separate submission reader confirms all
four original owners, effects and provider usage. This producer then uses the
same admitted MCP installation, complete Core domain and native byte checker.
It retains actual deployments, restart/replay/rollback and chronological ABBA
observations. It does not authenticate its own output or choose a task label.

The caller must own this complete invocation in the original 180+3 process
window and admit the parent with that same absolute deadline. A later physical
reader must check that owner and every original output before invoking the
pure judge. No provider, additional learner attempt or replacement key is
available here.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import time

from tools import hia_maintenance_runner as runner
from tools import hia_maintenance_judge as judge
from tools import hia_maintenance_submissions as submissions
from tools.hia_maintenance_cell import MCPBackend, KnownRejection, public_task
from tools.hia_maintenance_evidence import CellJournal, Evidence, encoded, read_regular, write_new
from tools.hia_maintenance_loaded import checked_abi_cases
from tools.hia_maintenance_mcp import PendingOutcome
from tools.hia_maintenance_parent import ParentAdmission
from tools.hia_maintenance_support import SupportedPackage


SCHEMA = "hepta.hia.maintenance-independent-audit.v3"
COMMITMENT_SCHEMA = "hepta.hia.maintenance-audit-commitment.v3"
PRIVATE_SCHEMA = "hepta.hia.maintenance-private-audit.v3"
SELF = "tools/hia_maintenance_audit.py"
VARIANTS = ("retain", "candidate.1", "candidate.2", "candidate.3")
WORK_NS = 180_000_000_000
NATIVE_NS = 10_000_000_000
MAX_RAW = 16 << 20
_ABSENT = object()


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_AUDIT: " + message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def original_interval(value):
    require(type(value) is dict and set(value) == {"origin_ns", "deadline_ns", "boot_id"},
            "the original complete supervisor interval is required")
    now = time.monotonic_ns()
    require(type(value["origin_ns"]) is type(value["deadline_ns"]) is int
            and 0 <= value["origin_ns"] <= now < value["deadline_ns"]
            and value["deadline_ns"] - value["origin_ns"] == WORK_NS
            and value["boot_id"] == runner.boot_id(),
            "the original 180-second audit interval cannot be renewed")
    return deepcopy(value)


def within(interval):
    require(interval["origin_ns"] <= time.monotonic_ns() < interval["deadline_ns"]
            and runner.boot_id() == interval["boot_id"], "original audit deadline or boot changed")


def check_sets(public, oracle_cases):
    """The registered case sets describe concrete checks the producer performs."""
    checked_abi_cases(public["export_abi"], oracle_cases, 1)
    repetitions = public["public_workload"]["repetitions"] * public["objective"]["future_workload_batches"]
    return {
        "semantic": deepcopy(oracle_cases),
        "abi": [{"operation": "complete-core-and-live-export-abi", "abi": deepcopy(public["export_abi"])}],
        "deployment": [{"operation": "conditional-adopt-exact-final-image"}],
        "load_check": [{"operation": "independent-core-object-final-and-sealed-live-rx-check"}],
        "use": [{"operation": "complete-returned-workload", "cases": deepcopy(public["public_workload"]["cases"]),
                 "repetitions": repetitions}],
        "recovery": [{"operation": name} for name in (
            "restart-original-mcp", "read-original-adoption-key", "use-selected-after-restart",
            "conditional-rollback-original-generation", "use-original-after-rollback")],
    }


def checked_commitment(raw, expected, plan):
    value = runner.canonical(raw, expected, "private-audit commitment manifest")
    runner.shape(value, {"schema", "protocol_sha256", "tasks"}, "private-audit commitment manifest")
    require(value["schema"] == COMMITMENT_SCHEMA, "private commitment schema")
    runner.digest(value["protocol_sha256"], "original protocol digest")
    tasks = value["tasks"]
    require(type(tasks) is list and len(tasks) == 10, "all original two calibration and eight heldout commitments")
    expected_tasks = {(row["phase"], row["public"]["sha256"]) for row in plan["cells"]}
    observed, identities = set(), set()
    for row in tasks:
        runner.shape(row, {"task_id", "phase", "public_sha256", "private_bundle"}, "private task commitment")
        judge.identifier(row["task_id"], "private task")
        require(row["task_id"] not in identities, "duplicate original private task")
        identities.add(row["task_id"])
        runner.digest(row["public_sha256"], "complete public task")
        require(row["phase"] in {"calibration", "heldout"}, "original task phase")
        key = (row["phase"], row["public_sha256"])
        require(key not in observed, "duplicated public/private task association")
        observed.add(key)
        runner.shape(row["private_bundle"], {"bytes", "sha256"}, "private bytes commitment")
        require(type(row["private_bundle"]["bytes"]) is int and 0 < row["private_bundle"]["bytes"] <= MAX_RAW,
                "bounded complete private bundle")
        runner.digest(row["private_bundle"]["sha256"], "complete private bundle")
    require(observed == expected_tasks, "private commitments differ from the entire frozen forty-cell plan")
    return value


def checked_private(raw, selected, commitment, public):
    require(pin(raw) == selected["private_bundle"], "private bundle differs from the original learner-plan commitment")
    value = runner.canonical(raw, selected["private_bundle"]["sha256"], "private audit bundle")
    runner.shape(value, {"schema", "task_id", "phase", "public_sha256", "registration", "oracle_cases"},
                 "complete private audit bundle")
    require(value["schema"] == PRIVATE_SCHEMA
            and all(value[key] == selected[key] for key in ("task_id", "phase", "public_sha256"))
            and value["task_id"] == public["id"] and value["public_sha256"] == sha256(encoded(public)).hexdigest(),
            "private audit cannot select another public task or phase")
    registration = value["registration"]
    judge._Judge(registration, {}).registration()
    require(registration["task_id"] == value["task_id"] and registration["cohort"] == value["phase"]
            and registration["protocol_sha256"] == commitment["protocol_sha256"]
            and encoded(registration["domain"]) == encoded(public["admissible_edit_domain"]["variants"]),
            "private registration altered the original public domain, protocol or cohort")
    sets = check_sets(public, value["oracle_cases"])
    expected = {name: {"sha256": sha256(encoded(rows)).hexdigest(), "cases": len(rows)}
                for name, rows in sets.items()}
    require(registration["check_sets"] == expected, "private registration omits or changes a complete required check set")
    return value, sets


class AbsentPrivateInput:
    """The exact audit input path was absent before submission admission."""

    def __init__(self, token, reference, parent_physical):
        require(token is _ABSENT, "capture the original absent private input")
        self.reference = deepcopy(reference)
        self.parent_physical = parent_physical
        self.received = False


def private_input_absent(reference):
    runner.file_reference(reference)
    require(reference["mode"] == 0o400, "private task input must be an immutable ordinary file")
    path = runner.physical_path(reference["path"], "original private input")
    require(path.parent.resolve(strict=True) == path.parent, "physical private input parent required")
    before = path.parent.stat()
    require(stat.S_ISDIR(before.st_mode) and before.st_uid == os.geteuid()
            and not before.st_mode & 0o077, "private input publication directory must be owned and private")
    try:
        path.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("E_HIA_MAINTENANCE_AUDIT: private input already existed before four-submission admission")
    # Directory size/mtime can change when the one expected input is published.
    physical = (before.st_dev, before.st_ino, before.st_mode, before.st_uid, before.st_gid)
    return AbsentPrivateInput(_ABSENT, reference, physical)


def receive_private(absent, closed, *, interval, evidence):
    require(type(absent) is AbsentPrivateInput and not absent.received,
            "original absent input can be received only once")
    require(type(closed) is submissions.ClosedSubmissionSet
            and closed.binding["audit_deadline_ns"] == interval["deadline_ns"],
            "actual closed submissions and original private input interval required")
    within(interval)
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
        "schema": "hepta.hia.maintenance-private-input-ready.v3", "task_id": closed.public["id"],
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
        raw, physical = runner.read_reference(absent.reference)
        absent.received = True
        within(interval)
        return raw, physical


def read_private(closed, plan, commitment_reference, private_reference, *, interval, evidence, absent=None):
    """Only this gate opens the judge's private files; no raw dict grants entry."""
    require(type(closed) is submissions.ClosedSubmissionSet, "actual four-submission readback capability required")
    require(closed.binding["audit_deadline_ns"] == interval["deadline_ns"],
            "private audit attempted to replace the original readback deadline")
    closed.check_files()
    within(interval)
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


def _system_bytes(path, maximum):
    """Bounded read of a named Linux identity file; proc files can have size 0."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode), "ordinary Linux host identity file")
        blocks, count = [], 0
        while True:
            part = os.read(fd, min(65536, maximum + 1 - count))
            if not part:
                break
            blocks.append(part); count += len(part)
            require(count <= maximum, "complete Linux host identity exceeds its bound")
        after = os.fstat(fd)
        require((before.st_dev, before.st_ino, before.st_mode, before.st_uid, before.st_gid)
                == (after.st_dev, after.st_ino, after.st_mode, after.st_uid, after.st_gid),
                "Linux host identity descriptor changed")
        return b"".join(blocks)
    finally:
        os.close(fd)


def timing_environment(public):
    require(os.uname().sysname == "Linux" and os.uname().machine == "x86_64", "registered native timing platform")
    machine = _system_bytes("/etc/machine-id", 4096)
    require(re.fullmatch(rb"[0-9a-f]{32}\n?", machine), "complete machine identity")
    cpu_raw = _system_bytes("/proc/cpuinfo", 4 << 20).decode("utf-8", "strict")
    # MHz is a live frequency reading; it is measured by the native timings,
    # not a stable CPU identity. Every other enumerated CPU field is retained.
    cpus = []
    for block in cpu_raw.strip().split("\n\n"):
        fields = {}
        for line in block.splitlines():
            if not line.strip():
                continue
            require(":" in line, "complete Linux CPU identity field")
            key, value = (part.strip() for part in line.split(":", 1))
            require(key not in fields, "duplicate Linux CPU identity field")
            if key != "cpu MHz":
                fields[key] = value
        cpus.append(fields)
    require(cpus and all("processor" in row and "flags" in row for row in cpus), "complete x86 CPU identities")
    cases = public["public_workload"]["cases"]
    repetitions = public["public_workload"]["repetitions"] * public["objective"]["future_workload_batches"]
    host = {"machine_id_sha256": sha256(machine).hexdigest(), "nodename": os.uname().nodename}
    return {
        "host_sha256": sha256(encoded(host)).hexdigest(),
        "boot_sha256": sha256(runner.boot_id().encode()).hexdigest(),
        "cpu_sha256": sha256(encoded(cpus)).hexdigest(), "isa": os.uname().machine,
        "affinity": sorted(os.sched_getaffinity(0)), "input_sha256": sha256(encoded(cases)).hexdigest(),
        "layout_sha256": sha256(encoded({"abi": public["export_abi"], "repetitions": repetitions,
                                         "case_order": cases})).hexdigest(),
        "workload_sha256": sha256(encoded({"cases": cases, "repetitions": repetitions})).hexdigest(),
    }


def parent_registration(admission):
    """Derive compact judge fields only from an actually admitted parent."""
    require(type(admission) is ParentAdmission, "actual parent reader required")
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
    return {
        "hepta_source": binding["sources"]["hepta"]["commit"], "hepta_tree": binding["sources"]["hepta"]["tree"],
        "runtime_source": binding["sources"]["runtime"]["commit"], "runtime_tree": binding["sources"]["runtime"]["tree"],
        "catalog_sha256": binding["catalog"]["sha256"], "package_sha256": distribution["package_sha256"],
        "compiler_sha256": sha256(compiler_raw).hexdigest(), "checker_sha256": sha256(checker_raw).hexdigest(),
        "installation_sha256": sha256(encoded(binding["installed_binding"])).hexdigest(),
        "source_inventory_sha256": outer["complete_source_inventory"]["sha256"],
        "acceptance_sha256": binding["acceptance_report"]["sha256"],
    }


def retain_bundle(evidence, directory):
    """Retain every small native-owner output and independent checker object."""
    directory = Path(directory)
    require(directory.resolve(strict=True) == directory and directory.is_dir(), "physical native audit output")
    result, total = [], 0
    for folder, directories, files in os.walk(directory, followlinks=False):
        directories.sort(); files.sort()
        for name in directories:
            path = Path(folder) / name
            require(not path.is_symlink() and path.is_dir(), "native output directory cannot redirect")
        for name in files:
            path = Path(folder) / name
            raw = read_regular(path, MAX_RAW)
            total += len(raw)
            require(len(result) < 16384 and total <= 512 << 20, "complete native audit output bound")
            result.append({"path": str(path), **pin(raw), "object_sha256": evidence.put(raw, binary=True)})
    return result


def observe_domain(backend, builds, private, registration_sha, submissions_sha, environment):
    directory = backend.root / "independent-loaded"
    directory.mkdir(mode=0o700, exist_ok=False)
    inputs = directory / "inputs"; inputs.mkdir(mode=0o700)
    variants = []
    for identifier in VARIANTS:
        built = builds[identifier]
        selected = inputs / identifier; selected.mkdir(mode=0o700)
        variants.append({"id": identifier, **{key: built[key]
                        for key in ("program_sha256", "object_sha256", "final_sha256")}})
        for filename, key in (("program.json", "program_sha256"), ("candidate.o", "object_sha256"),
                              ("candidate.so", "final_sha256")):
            write_new(selected / filename, backend.evidence.get(built[key]))
    now = time.monotonic_ns()
    remaining = min(backend.journal.deadline_ns - now, NATIVE_NS - backend.native_work_ns)
    require(remaining >= 100_000_000, "no remaining original cumulative native audit allowance")
    request = {"schema": "hepta.hia.maintenance-audit-loaded.v3", "variants": variants,
        "export_abi": backend.public["export_abi"], "oracle_cases": private["oracle_cases"],
        "workload_cases": backend.public["public_workload"]["cases"],
        "repetitions": backend.public["public_workload"]["repetitions"]
            * backend.public["objective"]["future_workload_batches"],
        "original_deadline_ns": backend.journal.deadline_ns, "native_deadline_ns": now + remaining,
        "native_allowance_ns": remaining, "original_boot_id": backend.journal.boot_id,
        "affinity": environment["affinity"], "parent_binding_sha256": backend.evidence.put(backend.admission.binding),
        "registration_sha256": registration_sha, "submissions_sha256": submissions_sha}
    write_new(directory / "request.json", encoded(request) + b"\n")
    command = backend.child_command("tools.hia_maintenance_audit_loaded", [
        "--request", str(directory / "request.json"), "--inputs", str(inputs),
        "--output", str(directory / "observation")])
    remaining = request["native_deadline_ns"] - time.monotonic_ns()
    require(remaining > 0, "native audit setup consumed its original remaining allowance")
    retained = None
    try:
        owner, elapsed = backend.own_native(command, directory, remaining)
    finally:
        retained = retain_bundle(backend.evidence, directory)
        backend.evidence.named("AUDIT-NATIVE-OUTPUTS.json", retained)
    require(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
            and owner["cleanup"]["complete"] is True and owner["cleanup"]["observed_echild"] is True,
            "original independent native owner is not completely terminal")
    raw = read_regular(directory / "observation/RESULT.json", MAX_RAW, mode=0o400)
    result = runner.strict_json(raw)
    require(result.get("status") == "completed" and result.get("resources_closed") is True
            and result.get("cleanup_errors") == [] and result.get("model_calls") == 0
            and result.get("parent_and_submissions_authenticated_by_this_child") is False
            and result.get("request_sha256") == sha256(encoded(request)).hexdigest()
            and result.get("registration_sha256") == registration_sha
            and result.get("submissions_sha256") == submissions_sha
            and result.get("original_deadline_ns") == backend.journal.deadline_ns
            and result.get("native_deadline_ns") == request["native_deadline_ns"]
            and result.get("native_allowance_ns") == request["native_allowance_ns"]
            and result.get("affinity") == environment["affinity"]
            and result.get("input_sha256") == environment["input_sha256"]
            and result.get("layout_sha256") == environment["layout_sha256"]
            and backend.native_work_ns <= NATIVE_NS, "complete independent loaded observation differs")
    require([row.get("id") for row in result["variants"]] == list(VARIANTS)
            and all(row["subject"] == variant for row, variant in zip(result["variants"], variants)),
            "all original exact Core/object/final subjects are required")
    return {"result": result, "result_sha256": backend.evidence.put(raw, binary=True),
            "owner_sha256": backend.evidence.put(owner), "observed_outer_wall_ns": elapsed,
            "native_work_ns": backend.native_work_ns, "outputs": retained}


def measured_action(backend, kind, identifier, built, operation, report):
    row = {"id": identifier + "." + kind, "kind": kind, "variant_id": identifier,
           "artifact_sha256": built["final_sha256"], "start_ns": time.monotonic_ns(),
           "end_ns": None, "status": "unknown", "receipt_sha256": None}
    report["transition_events"].append(row)
    try:
        value = operation()
        row["end_ns"] = time.monotonic_ns()
        # An operation may return just after the deadline. Keep its actual
        # complete returned value before refusing the late success; paid work
        # and a known return do not disappear from the failure record.
        row["actual_return_receipt_sha256"] = backend.evidence.put(value)
        require(row["start_ns"] < row["end_ns"] <= backend.journal.deadline_ns,
                "actual transition exceeded the original audit deadline")
        row.update(status="completed", receipt_sha256=row["actual_return_receipt_sha256"])
        return value
    except BaseException as error:
        row["end_ns"] = time.monotonic_ns()
        row["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
        raise


def run_audit(*, plan_path, expected_plan_sha256, task_id, audit_id, owner_interval,
              admission, support, commitment_reference, private_reference, output):
    """Produce original observations; a source-pinned owner/reader must finish."""
    interval = original_interval(owner_interval)
    require(type(admission) is ParentAdmission and type(support) is SupportedPackage
            and admission._deadline_ns == interval["deadline_ns"], "same original parent/support admission required")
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
        public = public_task(closed.public)
        plan_raw, _ = runner.read_regular(Path(plan_path), runner.LIMIT)
        plan = runner.validate_plan(plan_raw, expected_plan_sha256)
        study = runner.Study(plan["study"])
        require(Path(__file__).resolve(strict=True) == study.root / SELF and SELF in study.files,
                "independent audit producer is not from the frozen study source")
        runner.source_bytes(study.root, SELF, study.files[SELF])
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
