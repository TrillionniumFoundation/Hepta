"""Four settled submissions under the explicit current app-server profile.

Historical readers and their source remain unchanged. Their file/object, phase,
MCP, native-outcome and finite-variant relations are reused as physical reading
primitives. Current schemas, F/D/R parent bindings and app-server provider turns
have explicit adapters here; no legacy PROCESS.json or exec stream is inferred.

This read-only API starts no provider, task, native code or private audit. A real
current parent and support capability, a frozen complete plan and all original
settled arms are mandatory. Known failed work keeps its costs and cohort place.
Missing usage, pending effects or incomplete owners refuse the complete set.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import time

from tools import hia_maintenance_submissions as shared
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_parent as parent_reader
from tools import hia_maintenance_current_support as support_reader
from tools import hia_maintenance_app_server_admission as provider_reader
from tools import hia_maintenance_provider as prompt

SCHEMA = "hepta.hia.closed-maintenance-current-app-server-submissions.v1"
SELF = "tools/hia_maintenance_current_submissions.py"
_CLOSED = object()
require, exact_int = shared.require, shared.exact_int
UnsettledSubmissions = shared.UnsettledSubmissions

# Full original sources, not extracted functions or reconstructed old callers.
# Future changes require their own explicit profile/source review.
SHARED_GIT_BLOBS = {
'tools/hia_maintenance_submissions.py': 'e8d9ce8eead94fb9430d183f110b6bb863354d4d',
'tools/hia_maintenance_runner.py': 'bf9f416e0bbe8deffd522ef3d6e6c4c9f8e28e7b',
'tools/hia_maintenance_provider.py': '468f2c521c3e7ef0047b5b110dd02547a3c01dba',
'tools/hia_maintenance_judge.py': 'ac55445ba5a47ff05d1204b83005b0caa45e6714',
'tools/hia_maintenance_mcp.py': '99fd34aef5851c7e19deccf6bc383ad42008e126',
'tools/hia_maintenance_parent.py': '54305dc8963e9e96bdf68cc9f49a819d33cfe646',
'tools/hia_maintenance_support.py': '08a1c0f2d0d48131cbc4b0271c232fb1d1160dc4',
}


_PROVIDER_OBSERVATION_FIELDS = {"observed_readback_interval", "complete_bytes_read"}
_PROVIDER_BINDING_FIELDS = {
    "schema", "status", "provider_status", "within_original_remaining_allowance",
    "request", "receipt", "driver", "original_owner", "wire",
    "configuration_projection", "usage", "sources", "original_stream_pins",
    "physical_files", "private_post_configuration_wire", "original_invocation_interval",
    "parent_qualified", "cell_qualified", "private_audit_authorized",
    "model_weight_attested", "provider_http_request_count",
    "client_stdout_retention", "client_stderr_retention",
}


def provider_original_binding(binding):
    """A new observation must not change the original physical evidence identity.

    The complete capability is retained and rechecked separately. Only these
    two explicitly named reader costs are excluded; unknown future fields are
    refused instead of being silently dropped. Original provider work, inclusive
    usage, ownership, wire bytes and every source/physical identity remain bound.
    """
    require(type(binding) is dict and set(binding) ==
            _PROVIDER_BINDING_FIELDS | _PROVIDER_OBSERVATION_FIELDS
            and binding["schema"] == provider_reader.readback.SCHEMA,
            "complete known current provider binding fields required")
    observed = binding["observed_readback_interval"]
    require(type(observed) is dict and set(observed) == {"started_ns", "ended_ns"}
            and type(observed["started_ns"]) is type(observed["ended_ns"]) is int
            and 0 <= observed["started_ns"] <= observed["ended_ns"]
            and type(binding["complete_bytes_read"]) is int and binding["complete_bytes_read"] > 0,
            "actual complete provider observation costs required")
    return {key: deepcopy(value) for key, value in binding.items()
            if key in _PROVIDER_BINDING_FIELDS}


class Readback(shared.Readback):
    """Keep real app-server capabilities through the final physical reread."""
    def __init__(self, deadline_ns):
        require(type(deadline_ns) is int and 0 < deadline_ns-time.monotonic_ns() <= 180_000_000_000,
                "existing bounded current observation deadline required")
        super().__init__(deadline_ns)
        self._original_deadline_ns = deadline_ns
        self._providers = []

    def before(self):
        require(self.deadline_ns == self._original_deadline_ns,
                "current submission observation deadline was replaced")
        super().before()

    def retain_provider(self, capability):
        self.before()
        require(type(capability) is provider_reader.readback.AppServerReadback
                and capability._files.deadline_ns == self.deadline_ns,
                "actual current turn capability must share the original read-only deadline")
        binding = capability.binding
        require(runner.encoded(capability.check_files()) == runner.encoded(binding),
                "actual app-server turn changed at capture")
        provider_original_binding(binding)
        self._providers.append((capability, deepcopy(binding)))
        self.before()

    def terminal(self):
        self.before()
        super().terminal()
        for capability, binding in self._providers:
            self.before()
            require(runner.encoded(capability.check_files()) == runner.encoded(binding),
                    "actual app-server evidence changed at final readback")
        self.before()

    def provider_observations(self):
        """Complete original observations, including their distinct read costs."""
        self.before()
        return [deepcopy(binding) for _, binding in self._providers]

    def binding(self):
        return {**super().binding(),
                "app_server_capabilities": [provider_original_binding(binding)
                                            for _, binding in self._providers]}


def _provider_turns(row, plan, cell, events, objects, origin, owner_end_ns, *,
                    study, provider_parent_pid, interpreter):
    turns = cell.get("provider_turns")
    require(type(turns) is list and len(turns) <= 3, "original provider attempt count changed")
    model_events = [event for event in events if event["phase"] == "model"]
    require(len(turns) == len(model_events), "original model intent lost its actual provider outcome")
    references = objects.readback
    if row["phase"] == "heldout":
        calibration, calibration_binding = runner.calibrations(
            row["calibration"], row["arm"], plan, prompt, references,
            study=study, read_deadline_ns=references.deadline_ns)
    else:
        require(row["calibration"] == [], "calibration cell received another task's feedback")
        calibration, calibration_binding = [], []
    public_raw = references.read(row["public"])
    public = runner.canonical(public_raw, row["public"]["sha256"], "original public task")
    grammar = references.read(plan["grammar"]).decode("utf-8", "strict")
    charged, results = 0, []
    interval = {key: origin[key] for key in ("origin_ns", "deadline_ns", "boot_id")}
    for number, (turn, event) in enumerate(zip(turns, model_events), 1):
        charge = runner.calibration_turn(objects.root, turn, number, public, grammar,
            plan, prompt, references, study=study, original_interval=interval,
            provider_parent_pid=provider_parent_pid, interpreter=interpreter,
            read_deadline_ns=references.deadline_ns,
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
                and costs["remaining_tokens"] == max(0, 32768-charged) == actual["remaining_tokens"],
                "provider prompt reset or concealed original model usage")
        prompt_wall = exact_int(costs.get("observed_wall_ns"), "provider prompt wall")
        prompt_left = exact_int(costs.get("remaining_wall_ns"), "provider prompt remainder", minimum=1)
        delivery = exact_int(turn.get("timing_host_observed_end_ns"), "provider delivery endpoint")
        sampled = origin["deadline_ns"]-actual["remaining_wall_ns"]-origin["origin_ns"]
        require(prompt_wall+prompt_left == 180_000_000_000
                and event["start_offset_ns"] <= prompt_wall <= sampled <= event["operation_start_offset_ns"]
                and origin["origin_ns"]+event["end_offset_ns"] <= delivery <= owner_end_ns,
                "provider used a renewed allowance or another timing clock")
        require(runner.encoded(event.get("output")) == runner.encoded(actual)
                and type(event.get("model_tokens")) is int and event["model_tokens"] == charge
                and event.get("error") is None and event.get("status") in {"completed", "rejected", "failed"},
                "original provider outcome differs from the complete phase receipt")
        charged += charge
        results.append({"index": number, "receipt_sha256": turn["receipt_sha256"],
            "request_sha256": actual["request_sha256"], "charged_model_tokens": charge,
            "timing_host_observed_end_ns": delivery, "receipt": deepcopy(actual)})
    require(type(cell["costs"].get("known_model_tokens")) is int
            and charged == cell["costs"]["known_model_tokens"],
            "full original provider usage differs from its cell")
    return results, calibration_binding


def _arm(row, plan, study, combined, public, readback):
    output = Path(plan["output_root"]) / row["id"]
    readback.directory(output)
    result, result_reference = shared._raw_result(output / "RUNNER-RESULT.json", readback)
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
    launch, launch_reference = shared._raw_result(output / "LAUNCH.json", readback)
    require(launch.get("cell_id") == row["id"] and launch.get("arm") == row["arm"]
            and launch.get("phase") == row["phase"] and launch.get("public_task") == row["public"]
            and launch.get("study") == plan["study"] and launch.get("provider") == plan["provider"]
            and launch.get("output") == str(output) and launch.get("boot_id") == runner.boot_id()
            and launch.get("plan") == result["plan"]
            and launch_reference["sha256"] == result.get("launch_sha256"),
            "original permanent intent changed task, host, phase or source")
    originals, raw = {}, {}
    for name in shared.ORIGINAL_FILES:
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
    objects = shared.Objects(root, readback)
    require(objects.raw(row["public"]["sha256"]) == runner.encoded(public),
            "original cell did not retain its complete registered public task")
    events = shared._phase_ledger(cell, objects, origin)
    owner_end = exact_int(owner["cleanup"].get("started_ns"), "original owner cleanup start") + owner["cleanup"]["elapsed_ns"]
    require(owner_end >= origin["origin_ns"] + cell["costs"]["measured_wall_ns"],
            "original child costs extend beyond the actual owner lifetime")
    providers, calibration_binding = _provider_turns(row, plan, cell, events, objects, origin, owner_end,
        study=study, provider_parent_pid=owner["qualification_pid"], interpreter=command[0])
    protocol = shared._mcp_journal(root, cell, origin, combined, readback)
    native, selection_request = shared._native_outputs(root, names, objects, origin, combined, cell, study.root, public)
    variants = shared._variant_receipts(cell, objects, public, selection_request)
    native_work = cell.get("native_work_ns")
    require((type(native_work) is int and native_work >= 0)
            or (native_work is None and cell["status"] == "failed" and not native and protocol["wire_calls"] == 0),
            "original native cost is unknown after possible execution")
    require(cell["status"] == "failed" or native_work <= 10_000_000_000,
            "completed cell exceeded its original cumulative native allowance")
    outer = exact_int(result.get("outer_observed_wall_ns"), "complete original runner wall")
    pre_owner = exact_int(result.get("pre_owner_admission_wall_ns"), "original bootstrap wall")
    owner_wall = owner_end - origin["origin_ns"]
    require(pre_owner + owner_wall <= outer and type(result.get("known_model_tokens")) is int
            and result["known_model_tokens"] == cell["costs"]["known_model_tokens"]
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


def _parent_request(plan, request, selection_raw, deadline_ns):
    """Exact current selector/clock relation; dictionaries grant no admission."""
    selected = plan["parent"]
    source_selection = parent_reader.sources.selection(selection_raw, selected["source_selection"]["sha256"])
    require(type(request) is dict and all(request.get(name) == selected[name] for name in
                ("runtime_source", "frontend_source", "hepta_source", "campaign", "outer_sha256"))
            and request.get("source_selection_sha256") == selected["source_selection"]["sha256"]
            and runner.encoded(request.get("source_selection")) == runner.encoded(source_selection)
            and runner.encoded(request.get("release_archive")) == runner.encoded(selected["release_archive"]),
            "actual current parent differs from the frozen F/D/R source or installation")
    interval = request.get("owner_interval")
    parent_reader.source_clock(interval)
    require(type(deadline_ns) is int and interval["deadline_ns"] == deadline_ns,
            "current parent must share the original absolute audit deadline")


def _source_admission(study):
    modules = ((sys.modules[__name__], SELF), (runner, runner.SELF),
        (parent_reader, parent_reader.SELF),
        (parent_reader.sources, "tools/hia_maintenance_current_sources.py"),
        (support_reader, "tools/hia_maintenance_current_support.py"),
        (provider_reader, provider_reader.SELF),
        (provider_reader.readback, "tools/hia_maintenance_app_server_readback.py"))
    for module, name in (*modules, *((sys.modules[name[:-3].replace('/', '.')], name)
                                     for name in SHARED_GIT_BLOBS)):
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root/name,
                "current submission reader was not loaded from the frozen complete study")
        runner.source_bytes(study.root, name, study.files[name])
        if name in SHARED_GIT_BLOBS:
            require(study.files[name]["git_blob"] == SHARED_GIT_BLOBS[name],
                    "shared original reading source changed without an explicit current profile")


class ClosedSubmissionSet(shared.ClosedSubmissionSet):
    """Current-profile capability; historical exact-type consumers refuse it.

    Only the unchanged physical recheck and finite-variant accessors are shared.
    The current constructor cannot be reached through the historical public API.
    """
    def __init__(self, token, **arguments):
        require(token is _CLOSED, "use the real current four-submission reader")
        require(arguments["binding"]["schema"] == SCHEMA,
                "current submissions cannot relabel a historical evidence set")
        super().__init__(shared._CLOSED, **arguments)

    @property
    def provider_observations(self):
        return self._readback.provider_observations()

    def ref_bytes(self, reference):
        """Read only an original file already captured by this closed set."""
        require(not self._broken, "current submission capability is already unsettled")
        try:
            require(type(reference) is dict and type(reference.get("path")) is str,
                    "complete original captured file reference required")
            captured = self._readback.rows.get(reference["path"])
            require(captured is not None
                    and runner.encoded(captured["reference"]) == runner.encoded(reference),
                    "file is outside the complete original current submission inventory")
            raw, observed = self._readback.observed(Path(reference["path"]),
                maximum=reference["bytes"], mode=reference["mode"])
            require(runner.encoded(observed) == runner.encoded(reference),
                    "complete original current submission bytes changed")
            return raw
        except Exception as error:
            self._broken = True
            if isinstance(error, UnsettledSubmissions):
                raise
            raise UnsettledSubmissions("original current submission file changed: " + str(error)) from error


def read_submissions(plan_path, expected_plan_sha256, task_id, *, admission, support, deadline_ns):
    """Read current public submissions before any private audit input is read."""
    try:
        require(type(admission) is parent_reader.CurrentParentAdmission
                and type(support) is support_reader.SupportedPackage,
                "actual current ParentAdmission and SupportedPackage readers are required")
        readback = Readback(deadline_ns)
        path = runner.physical_path(str(plan_path), "frozen current plan")
        plan_raw, plan_reference = readback.observed(path, maximum=runner.LIMIT)
        require(plan_reference["sha256"] == runner.digest(expected_plan_sha256, "frozen current plan digest"),
                "complete frozen current plan bytes differ")
        plan = runner.validate_plan(plan_raw, expected_plan_sha256)
        study = runner.Study(plan["study"])
        readback.before(); _source_admission(study)
        protocol_binding = runner.protocol_admission(study, plan, parent_reader)
        selection_raw = readback.read(plan["parent"]["source_selection"])
        _parent_request(plan, admission._request, selection_raw, deadline_ns)
        parent_binding = admission.check_parent()
        require(sha256(runner.encoded(parent_binding)).hexdigest() == plan["parent"]["binding_sha256"],
                "actual complete current parent differs from this frozen plan")
        support_binding = support.check_files()
        support_raw = readback.read(plan["support"]["manifest"])
        require(runner.encoded(support_binding) == support_raw
                and sha256(support_raw).hexdigest() == plan["support"]["binding_sha256"]
                and support.package_root == Path(plan["support"]["output"])/"package"
                and support_binding.get("parent_binding_sha256") == plan["parent"]["binding_sha256"]
                and support_binding.get("schema") == support_reader.SCHEMA,
                "actual current support is not from this same qualified parent")
        combined = runner.CombinedAdmission(admission, support, plan["study"])
        public, rows = shared._public_rows(plan, task_id, readback)
        readback.verify_file(plan["provider"]["binary"])
        arms = {arm: _arm(rows[arm], plan, study, combined, public, readback) for arm in runner.ARMS}
        require(all(arms[arm]["result"]["plan"] == plan_reference for arm in runner.ARMS),
                "four current submissions do not bind this actual original plan file")

        def recheck():
            readback.before()
            _parent_request(plan, admission._request, readback.read(plan["parent"]["source_selection"]), deadline_ns)
            study.check()
            require(runner.encoded(admission.check_parent()) == runner.encoded(parent_binding)
                    and runner.encoded(support.check_files()) == runner.encoded(support_binding),
                    "current qualified parent or complete observer support changed")
            readback.before()

        recheck(); readback.terminal()
        binding = {"schema": SCHEMA, "plan": plan_reference, "task_id": task_id,
            "audit_commitment_sha256": plan["audit_commitment_sha256"],
            "public_task": rows[runner.ARMS[0]]["public"], "phase": rows[runner.ARMS[0]]["phase"],
            "study": deepcopy(plan["study"]), "parent_binding_sha256": plan["parent"]["binding_sha256"],
            "support_binding_sha256": plan["support"]["binding_sha256"], "provider": deepcopy(plan["provider"]),
            "current_profile": protocol_binding, "timing_boot_id": runner.boot_id(),
            "audit_deadline_ns": deadline_ns,
            "arms": {arm: {"cell_id": arms[arm]["cell_id"], "status": arms[arm]["status"],
                            "runner_reference": arms[arm]["runner_reference"]} for arm in runner.ARMS},
            "physical_readback": readback.binding(), "all_four_original_submissions_closed": True,
            "private_inputs_read_by_this_reader": False, "independent_task_label": "UNSETTLED",
            "actual_study_decision_or_benefit_qualified": False,
            "historical_exec_evidence_inferred": False}
        return ClosedSubmissionSet(_CLOSED, public=public, phase=binding["phase"], arms=arms,
                                   binding=binding, readback=readback, recheck=recheck)
    except Exception as error:
        if isinstance(error, UnsettledSubmissions):
            raise
        raise UnsettledSubmissions("current four-arm closure could not be confirmed: "+str(error)) from error
