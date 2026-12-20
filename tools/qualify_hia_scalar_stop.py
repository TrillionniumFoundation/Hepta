"""Consume the fixed no-gain evidence, stop, and freshly execute its incumbent.

The private state is a qualification fixture, not a product adoption slot.
Historical measurements are never rerun or charged as current spend.
"""
from __future__ import annotations
import time

ENTRY_STARTED_NS = time.monotonic_ns()

import argparse
from contextlib import ExitStack
import ctypes
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from tools import hia_scalar_stop_qualification as qualification
from tools.hia_scalar_stop_qualification import (EvidenceRejected, archive_members,
    digest, dispatch_stop, qualify, read_regular, require, strict_json, validate_members, wire)
from tools.hia_agent_codex_transport import identity as executable_identity, run_owned

SCHEMA = "hepta.hia.scalar-stop-consumer.v1"
BUDGET_NS = 60_000_000_000
PROOF_MS = 15000
MEMORY_BYTES = 512 * 1024 * 1024
HIGH_WORDS = (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00)
POLICY = "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1"
LAYOUT = "hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1"
OWNER_FILES = (
    "tools/hia_scalar_stop_qualification.py", "tools/qualify_hia_scalar_stop.py",
    "tools/qualify_hia_scalar_abi_timing.py", "tools/qualify_hia_scalar_abi_reuse_timing.py",
    "tools/hia_agent_codex_transport.py",
    "benchmarks/hia_scalar_abi_timing/PROTOCOL.json",
    "benchmarks/hia_scalar_abi_reuse/PROTOCOL.json",
)


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(wire(value) + b"\n")
    return digest(read_regular(path))


def sources():
    return {"hepta": qualification.common.source_identity(ROOT),
        "owners": {name: digest(read_regular(ROOT / name)) for name in OWNER_FILES}}


def contract():
    return {"schema": SCHEMA + ".protocol", "history_sha256": qualification.HISTORY_SHA256,
        "historical_samples": 124, "incumbent": qualification.INCUMBENT,
        "candidate": qualification.CANDIDATE, "objective": "latency and complete lifecycle qualification",
        "decision": "HOLD when no qualified latency benefit or missing future-use/full-cost evidence",
        "continuation": "one fresh-proof same-image incumbent execution; no candidate dispatch",
        "input_domain": "all 256 u8 values under four explicit high-word patterns",
        "high_words": [str(value) for value in HIGH_WORDS], "formula": "(3*x+1) mod 256",
        "native_calls": 1024, "proof_timeout_ms": PROOF_MS, "memory_bytes": MEMORY_BYTES,
        "total_wall_budget_ns": BUDGET_NS, "candidate_search_allowed": False,
        "candidate_adoption_allowed": False, "native_ndu_evaluations": 0,
        "task_qualification": "deterministic incumbent-consumption fixture",
        "real_user_demand_qualified": False, "economic_benefit_established": False,
        "historical_latency_experiment_repeated": False,
        "historical_spend_charged_as_new": False,
        "unmeasured_costs": ["interpreter startup before driver entry", "final record serialization",
            "historical engineering and human review", "complete Agent/provider costs",
            "physical energy", "monetary cost", "future real-task demand and benefit"]}


class Journal:
    def __init__(self, output, origin):
        self.output, self.origin, self.cursor = output, origin, origin
        self.events = []

    def step(self, phase, action, operation):
        operation_start = time.monotonic_ns()
        status, result = "failed", None
        try:
            require(operation_start < self.origin + BUDGET_NS,
                    "the original controller budget expired before dispatch")
            result = operation()
            require(time.monotonic_ns() < self.origin + BUDGET_NS,
                    "the original controller budget expired during the action")
            status = "completed"
            return result
        except BaseException as error:
            result = {"error": {"type": type(error).__name__, "message": str(error)[:4096]}}
            raise
        finally:
            operation_end = time.monotonic_ns()
            index = len(self.events)
            receipt = f"receipts/{index:02d}-{phase}.json"
            receipt_sha = save(self.output / receipt, result)
            end = time.monotonic_ns()
            late_receipt = status == "completed" and end >= self.origin + BUDGET_NS
            if late_receipt:
                status = "failed"
            event = {"index": index, "phase": phase, "action": action, "status": status,
                "start_offset_ns": self.cursor - self.origin, "end_offset_ns": end - self.origin,
                "wall_ns": end - self.cursor, "nested_operation_wall_ns": operation_end - operation_start,
                "receipt": receipt, "receipt_sha256": receipt_sha,
                "budget_expired_during_receipt": late_receipt}
            save(self.output / f"events/{index:02d}.json", event)
            self.events.append(event)
            self.cursor = end
            if late_receipt:
                raise EvidenceRejected("the original controller budget expired before receipt publication")


def _fresh_subject(program, object_bytes, final_bytes):
    return {"core_sha256": program.sha256, "input_sha256": program.input_sha256,
        "object_sha256": digest(object_bytes), "final_image_sha256": digest(final_bytes),
        "entry_symbol": "affine", "foreign_buffer_exports": [],
        "artifact_layout": LAYOUT, "scalar_instruction_profile": POLICY}


def incumbent_child(inputs_path, output):
    """The sole executable continuation; historical proof data is not an input."""
    from hepta.hia_agent_runner import _child_setup
    output = Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    report = {"schema": SCHEMA + ".incumbent", "status": "failed", "process_id": os.getpid(),
        "fresh_proof_requested": False, "fresh_proof_complete": False,
        "native_code_executed": False, "observations": [], "candidate_executed": False,
        "historical_proof_used_as_authority": False, "same_function_pointer": False}
    memory_fd = None
    try:
        inputs_raw = read_regular(inputs_path)
        inputs = strict_json(inputs_raw)
        require(set(inputs) == {"schema", "registration_sha256", "history_sha256",
                "source_identity", "incumbent", "parent_pid", "deadline_ns", "input_files"}
                and inputs["schema"] == SCHEMA + ".execution-inputs"
                and inputs["history_sha256"] == qualification.HISTORY_SHA256,
                "unknown incumbent execution inputs")
        require(type(inputs["deadline_ns"]) is int and inputs["deadline_ns"] > time.monotonic_ns()
                and type(inputs["parent_pid"]) is int and inputs["parent_pid"] == os.getppid(),
                "original parent/deadline differs")
        report["inputs_sha256"] = digest(inputs_raw)
        report["registration_sha256"] = inputs["registration_sha256"]
        report["source_identity"] = inputs["source_identity"]
        qualification.common.require_host()
        require(sources() == inputs["source_identity"], "current consumer source changed")
        memory_fd = _child_setup(inputs["parent_pid"], MEMORY_BYTES, 60, observe_own_memory=True)
        report.update(parent_death_guard=True, address_space_limit_bytes=MEMORY_BYTES,
                      core_dump_disabled=True, own_memory_descriptor=True)
        folder = Path(inputs_path).parent / "incumbent-inputs"
        require(set(inputs["input_files"]) == {"core.json", "object.o", "final.so"},
                "only exact incumbent inputs are admitted")
        captured = {name: read_regular(folder / name) for name in inputs["input_files"]}
        require({name: digest(raw) for name, raw in captured.items()} == inputs["input_files"],
                "captured incumbent bytes changed")
        api = qualification.common.product_api(ROOT)
        program = api.program.verify_program(strict_json(captured["core.json"]))
        object_bytes, final_bytes = captured["object.o"], captured["final.so"]
        incumbent = inputs["incumbent"]
        require(incumbent["arm"] == qualification.INCUMBENT and incumbent["kind"] == "leaf2"
                and incumbent["object_sha256"] == digest(object_bytes)
                and incumbent["artifact_sha256"] == digest(final_bytes)
                and incumbent["core_sha256"] == program.sha256
                and incumbent["proof_options"] == {"artifact_layout": LAYOUT,
                    "scalar_instruction_profile": POLICY},
                "selected incumbent or its proof policy differs")
        remaining_ms = (inputs["deadline_ns"] - time.monotonic_ns()) // 1_000_000
        require(remaining_ms >= 100, "original budget leaves no fresh proof allowance")
        report["fresh_proof_requested"] = True
        validation = api.safe.validate_safe_core_artifact(program, object_bytes, final_bytes,
            timeout_ms=min(PROOF_MS, remaining_ms), query_directory=output / "queries",
            artifact_layout=LAYOUT, scalar_instruction_profile=POLICY)
        qualification.common.proof_complete(validation, api)
        require(validation["subject"] == _fresh_subject(program, object_bytes, final_bytes)
                and validation["solver"]["name"] == "Z3" and validation["solver"]["version"] == "4.15.4"
                and validation["checker"]["producer_reemission_used"] is False,
                "fresh incumbent proof scope or solver differs")
        report["proof_sha256"] = save(output / "PROOF.json", validation)
        report["fresh_proof_complete"] = True
        require(time.monotonic_ns() < inputs["deadline_ns"], "budget expired before loading")
        with ExitStack() as stack:
            original, descriptor, function = stack.enter_context(qualification.common.loaded_library(
                api, folder / "final.so", incumbent["artifact_sha256"], "affine"))
            require(original == final_bytes, "sealed bytes differ from freshly proved final bytes")
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            address = ctypes.cast(function, ctypes.c_void_p).value
            def observe():
                return api.loaded.bind_loaded_safe_core_artifact(object_bytes, final_bytes,
                    "affine", descriptor, function, artifact_layout=LAYOUT, memory_fd=memory_fd)
            before = observe()
            require(before["image_binding"] == validation["image_binding"],
                    "current loaded bytes differ from fresh proof")
            report.update(before_binding=before, function_address=address)
            for high in HIGH_WORDS:
                require(time.monotonic_ns() < inputs["deadline_ns"], "budget expired before invocation")
                for low in range(256):
                    returned = int(function(high | low))
                    report["native_code_executed"] = True
                    report["observations"].append({"input_u64": str(high | low), "logical_u8": low,
                                                   "full_rax": str(returned)})
                    require(returned == (3 * low + 1) & 255, "incumbent complete-RAX result differs")
            after = observe()
            require(after == before and ctypes.cast(function, ctypes.c_void_p).value == address,
                    "current incumbent image or function pointer changed")
            report.update(after_binding=after, same_function_pointer=True, full_rax_calls=1024)
            function = None
        require(sources() == inputs["source_identity"], "consumer source changed during continuation")
        require(time.monotonic_ns() < inputs["deadline_ns"], "original deadline expired before terminal")
        report.update(status="completed", original_deadline_met=True,
                      source_unchanged=True, artifact_sha256=digest(final_bytes),
                      object_sha256=digest(object_bytes))
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)[:4096]}
    finally:
        if memory_fd is not None:
            os.close(memory_fd)
        report["child_wall_ns"] = time.monotonic_ns() - ENTRY_STARTED_NS
        pin = save(output / "INCUMBENT.json", report)
        print(wire({"status": report["status"], "report_sha256": pin}).decode(), flush=True)
    return 0 if report["status"] == "completed" else 2


class IncumbentOwner:
    def __init__(self, output, registration, history, deadline, source_identity, python_identity):
        self.output, self.registration, self.history, self.deadline = output, registration, history, deadline
        self.source_identity, self.python_identity = source_identity, python_identity
        self.attempts = 0

    def execute_incumbent(self, selected_artifact):
        require(self.attempts == 0 and selected_artifact == self.history["incumbent"]["artifact_sha256"],
                "only one retained incumbent continuation is admitted")
        require(sources() == self.source_identity and executable_identity(sys.executable) == self.python_identity,
                "registered consumer source or interpreter changed before continuation")
        self.attempts += 1
        inputs = {"schema": SCHEMA + ".execution-inputs", "registration_sha256": self.registration,
            "history_sha256": qualification.HISTORY_SHA256, "source_identity": self.source_identity,
            "incumbent": self.history["incumbent"], "parent_pid": os.getpid(),
            "deadline_ns": self.deadline,
            "input_files": {name: digest(read_regular(self.output / "incumbent-inputs" / name))
                            for name in ("core.json", "object.o", "final.so")}}
        save(self.output / "EXECUTION_INPUTS.json", inputs)
        remaining = (self.deadline - time.monotonic_ns()) / 1_000_000_000 - 3
        require(remaining > 0, "no original allowance remains for owned continuation and cleanup")
        process = run_owned([sys.executable, "-B", str(Path(__file__).resolve()), "incumbent-child",
            "--inputs", str(self.output / "EXECUTION_INPUTS.json"), "--output", str(self.output / "incumbent")],
            self.output, self.output / "transport", wall_seconds=remaining,
            transport_limits={"stdout_limit_bytes": 1048576, "stderr_limit_bytes": 1048576,
                              "max_jsonl_line_bytes": 1048576})
        require(process["status"] == "exited" and process["returncode"] == 0
                and all(process.get(key) is True for key in
                        ("leader_reaped", "streams_complete", "cleanup_confirmed")),
                "owned incumbent process did not complete with confirmed cleanup")
        require(executable_identity(sys.executable) == self.python_identity,
                "registered interpreter changed during continuation")
        terminal = strict_json(read_regular(self.output / "transport/stdout.raw"))
        require(read_regular(self.output / "transport/stderr.raw") == b""
                and terminal["status"] == "completed"
                and terminal["report_sha256"] == digest(read_regular(self.output / "incumbent/INCUMBENT.json")),
                "original incumbent terminal bytes differ")
        return {"process": process, "report_sha256": terminal["report_sha256"],
                "attempts": self.attempts, "candidate_search_performed": False,
                "candidate_adoption_performed": False}


def _snapshot(output, name):
    raw = read_regular(output / "state/slot.json")
    with (output / name).open("xb") as stream:
        stream.write(raw)
    return digest(raw)


def run(history_path, output, *, origin=None):
    origin = time.monotonic_ns() if origin is None else origin
    output = Path(output).absolute()
    require(not output.exists() and output.parent.is_dir(), "output must be one new private directory")
    output.mkdir(mode=0o700)
    deadline = origin + BUDGET_NS
    journal = Journal(output, origin)
    history = decision = owner = None
    failure = None
    source_before = sources()
    registration = {"schema": SCHEMA + ".registration", "protocol": contract(),
        "source_identity": source_before, "history_sha256": qualification.HISTORY_SHA256,
        "economic_context": {key: None for key in qualification.HORIZON_FIELDS},
        "original_budget_ns": BUDGET_NS, "clock": "time.monotonic_ns",
        "origin_monotonic_ns": origin, "parent_pid": os.getpid(),
        "python_invocation": sys.executable, "python_identity": executable_identity(sys.executable),
        "consumer_root": str(ROOT), "output_root": str(output),
        "state_scope": "private qualification fixture only; no product adoption slot"}
    registration_sha = save(output / "REGISTRATION.json", registration)
    try:
        def admit_history():
            raw = read_regular(history_path)
            with (output / "HISTORY.zip").open("xb") as stream:
                stream.write(raw)
            members = archive_members(raw)
            validated = validate_members(members)
            for name in ("core.json", "object.o", "final.so"):
                path = output / "incumbent-inputs" / name
                path.parent.mkdir(exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(members[qualification.PREFIX + "arms/" + qualification.INCUMBENT + "/" + name])
            save(output / "state/slot.json", {"schema": SCHEMA + ".private-slot",
                "generation": 0, "artifact_sha256": validated["incumbent"]["artifact_sha256"],
                "candidate_search_count": 0, "candidate_adoption_count": 0})
            _snapshot(output, "STATE_BEFORE.json")
            save(output / "HISTORY_VERIFICATION.json", validated)
            return validated
        history = journal.step("history", "verify the complete original 124-sample denominator", admit_history)
        decision = journal.step("controller", "qualify before any candidate continuation",
            lambda: qualify(history, registration["economic_context"]))
        save(output / "DECISION.json", decision)
        owner = IncumbentOwner(output, registration_sha, history, deadline,
                               source_before, registration["python_identity"])
        continuation = journal.step("incumbent", "consume HOLD and execute the retained incumbent once",
            lambda: dispatch_stop(decision, owner))
        def finalize():
            after = _snapshot(output, "STATE_AFTER.json")
            require(after == digest(read_regular(output / "STATE_BEFORE.json")),
                    "private incumbent state changed during stop consumption")
            require(sources() == source_before, "qualification source changed")
            require(time.monotonic_ns() < deadline, "original outer budget exhausted")
            return {"state_unchanged": True, "state_sha256": after,
                "candidate_search_performed": False, "candidate_adoption_performed": False,
                "incumbent_attempts": owner.attempts, "source_unchanged": True,
                "owned_cleanup_confirmed": continuation["process"]["cleanup_confirmed"]}
        journal.step("finalize", "check retained state, complete source and cleanup", finalize)
    except BaseException as error:
        failure = {"type": type(error).__name__, "message": str(error)[:4096]}
    elapsed = journal.cursor - origin
    save(output / "EVENTS.json", journal.events)
    result = {"schema": SCHEMA + ".result", "status": "completed" if failure is None else "failed",
        "registration_sha256": registration_sha, "failure": failure,
        "policy_status": None if decision is None else decision["status"],
        "mechanism_complete": failure is None, "real_agent_economic_qualification": "HOLD",
        "performance_advantage_established": False, "economic_benefit_established": False,
        "native_ndu_evaluated": False, "candidate_search_performed": False,
        "candidate_adoption_performed": False, "incumbent_attempts": 0 if owner is None else owner.attempts,
        "current_observed_outer_wall_ns": elapsed,
        "current_cost_scope": "continuous driver-entry through final state/cleanup observation; nested process/proof times are not added again",
        "current_provider_invocations": 0, "current_model_tokens": 0,
        "historical_costs_are_not_current_spend": True, "complete_agent_costs": None,
        "future_use_horizon": None, "unmeasured_costs": contract()["unmeasured_costs"],
        "original_receipts_authenticated": False, "events": journal.events}
    save(output / "RESULT.json", result)
    inventory = []
    for path in sorted(output.rglob("*")):
        if path.is_file():
            raw = read_regular(path)
            inventory.append({"path": str(path.relative_to(output)), "bytes": len(raw), "sha256": digest(raw)})
    save(output / "EVIDENCE_INDEX.json", {"schema": SCHEMA + ".evidence-index", "files": inventory,
        "scope": "all original files including failed attempts; index self-serialization is outside the cost endpoint"})
    return result


def _verify_child(output, registration, history, execution):
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    inputs_raw = read_regular(output / "EXECUTION_INPUTS.json")
    inputs = strict_json(inputs_raw)
    require(inputs["registration_sha256"] == digest(read_regular(output / "REGISTRATION.json"))
            and inputs["source_identity"] == registration["source_identity"]
            and inputs["incumbent"] == history["incumbent"]
            and set(inputs["input_files"]) == {"core.json", "object.o", "final.so"}
            and inputs["parent_pid"] == registration["parent_pid"]
            and inputs["deadline_ns"] == registration["origin_monotonic_ns"] + BUDGET_NS,
            "original continuation inputs differ")
    process = strict_json(read_regular(output / "transport/PROCESS.json"))
    require(process == execution["process"] and process["status"] == "exited" and process["returncode"] == 0
            and process["argv"] == [registration["python_invocation"], "-B",
                registration["consumer_root"] + "/tools/qualify_hia_scalar_stop.py", "incumbent-child",
                "--inputs", registration["output_root"] + "/EXECUTION_INPUTS.json",
                "--output", registration["output_root"] + "/incumbent"]
            and process["cwd"] == registration["output_root"]
            and set(process["files"]) == {"stdin.raw", "stdout.raw", "stderr.raw"}
            and type(process["wall_ns"]) is int and 0 < process["wall_ns"] <= BUDGET_NS
            and 0 < process["wall_limit_seconds"] <= BUDGET_NS / 1_000_000_000
            and all(process.get(key) is True for key in ("cleanup_confirmed", "leader_reaped", "streams_complete")),
            "owned process cleanup or original exit differs")
    for name, identity in process["files"].items():
        raw = read_regular(output / "transport" / name)
        require(digest(raw) == identity["sha256"] and len(raw) == identity["bytes"], "original process stream differs")
    require(read_regular(output / "transport/stdin.raw") == b""
            and read_regular(output / "transport/stderr.raw") == b"", "unexpected native child stdin/stderr")
    raw = read_regular(output / "incumbent/INCUMBENT.json")
    terminal = strict_json(read_regular(output / "transport/stdout.raw"))
    require(terminal == {"status": "completed", "report_sha256": digest(raw)}
            and execution["report_sha256"] == digest(raw), "actual process terminal lost its report binding")
    report = strict_json(raw)
    require(report["schema"] == SCHEMA + ".incumbent" and report["status"] == "completed"
            and report["process_id"] == process["pid"] and report["inputs_sha256"] == digest(inputs_raw)
            and report["registration_sha256"] == inputs["registration_sha256"]
            and report["source_identity"] == inputs["source_identity"]
            and all(report.get(key) is True for key in ("fresh_proof_requested", "fresh_proof_complete",
                "native_code_executed", "same_function_pointer", "original_deadline_met",
                "source_unchanged", "parent_death_guard", "core_dump_disabled", "own_memory_descriptor"))
            and report["address_space_limit_bytes"] == MEMORY_BYTES
            and report["candidate_executed"] is False and report["historical_proof_used_as_authority"] is False,
            "current incumbent report lacks its actual fresh execution contract")
    captured = {name: read_regular(output / "incumbent-inputs" / name) for name in inputs["input_files"]}
    require({name: digest(raw) for name, raw in captured.items()} == inputs["input_files"],
            "original incumbent input bytes differ")
    program = verify_program(strict_json(captured["core.json"]))
    object_bytes, final_bytes = captured["object.o"], captured["final.so"]
    require(digest(object_bytes) == history["incumbent"]["object_sha256"] == report["object_sha256"]
            and digest(final_bytes) == history["incumbent"]["artifact_sha256"] == report["artifact_sha256"],
            "actual continuation selected different bytes")
    validation_raw = read_regular(output / "incumbent/PROOF.json")
    validation = strict_json(validation_raw)
    require(digest(validation_raw) == report["proof_sha256"]
            and validation["subject"] == _fresh_subject(program, object_bytes, final_bytes)
            and validation["ok"] is True and validation["complete"] is True
            and validation["status"] == "smt_validated"
            and validation["validation_mode"] == "independent_supplied_bytes"
            and validation["profile"] == validation["artifact_input_profile"] ==
                "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1"
            and validation["checker"]["producer_reemission_used"] is False
            and validation["solver"]["name"] == "Z3" and validation["solver"]["version"] == "4.15.4"
            and all(registration["source_identity"]["hepta"].get(key) == value
                    for key, value in validation["source_identity"].items()),
            "current proof receipt subject or source differs")
    require(len(validation["obligations"]) == len(ARTIFACT_OBLIGATIONS), "current proof is incomplete")
    for index, (row, (label, expected)) in enumerate(zip(validation["obligations"], ARTIFACT_OBLIGATIONS)):
        name = f"{index:02d}-{label}.smt2"
        require(row["name"] == label and row["expected"] == row["result"] == expected
                and row["query_file"] == name
                and row["query_sha256"] == digest(read_regular(output / "incumbent/queries" / name))
                and strict_json(read_regular(output / "incumbent/queries" / (name + ".result.json"))) == row,
                "current proof query bytes/results differ")
    binding = bind_scalar_leaf_artifact(object_bytes, final_bytes, "affine")["binding"]
    before = report["before_binding"]
    require(before == report["after_binding"] and before["image_binding"] == validation["image_binding"] == binding
            and before["exact_sealed_file_bytes_observed"] is True
            and before["exact_live_executable_bytes_observed"] is True
            and before["serialized_evidence_is_authority"] is False
            and report["full_rax_calls"] == 1024
            and type(report["function_address"]) is int and report["function_address"] > 0,
            "current same-pointer sealed/live image binding differs")
    expected = [{"input_u64": str(high | low), "logical_u8": low, "full_rax": str((3 * low + 1) & 255)}
                for high in HIGH_WORDS for low in range(256)]
    require(report["observations"] == expected, "actual incumbent complete-RAX observations differ")
    return report


def verify(output):
    output = Path(output).resolve(strict=True)
    require(not any(path.is_symlink() for path in output.rglob("*")), "current evidence contains symlinks")
    index = strict_json(read_regular(output / "EVIDENCE_INDEX.json"))
    require(index["schema"] == SCHEMA + ".evidence-index" and type(index["files"]) is list,
            "unknown current evidence inventory")
    names = set()
    for row in index["files"]:
        name = row["path"]
        require(type(name) is str and not Path(name).is_absolute() and ".." not in Path(name).parts
                and "\\" not in name and name not in names and name != "EVIDENCE_INDEX.json",
                "duplicate or escaping current evidence member")
        raw = read_regular(output / name)
        require(len(raw) == row["bytes"] and digest(raw) == row["sha256"], "current original member changed")
        names.add(name)
    require({str(path.relative_to(output)) for path in output.rglob("*") if path.is_file()}
            == names | {"EVIDENCE_INDEX.json"}, "current evidence has missing or extra files")
    registration_raw = read_regular(output / "REGISTRATION.json")
    registration = strict_json(registration_raw)
    require(registration["schema"] == SCHEMA + ".registration" and registration["protocol"] == contract()
            and registration["source_identity"] == sources()
            and registration["history_sha256"] == qualification.HISTORY_SHA256
            and registration["original_budget_ns"] == BUDGET_NS,
            "current registration/protocol/source differs")
    history = validate_members(archive_members(read_regular(output / "HISTORY.zip")))
    require(strict_json(read_regular(output / "HISTORY_VERIFICATION.json")) == history,
            "retained historical qualification differs")
    decision = qualify(history, registration["economic_context"])
    require(strict_json(read_regular(output / "DECISION.json")) == decision, "retained HOLD decision differs")
    result = strict_json(read_regular(output / "RESULT.json"))
    events = strict_json(read_regular(output / "EVENTS.json"))
    require(result["schema"] == SCHEMA + ".result" and result["status"] == "completed"
            and result["failure"] is None and result["registration_sha256"] == digest(registration_raw)
            and result["policy_status"] == "HOLD" and result["mechanism_complete"] is True
            and result["real_agent_economic_qualification"] == "HOLD"
            and result["economic_benefit_established"] is False
            and result["performance_advantage_established"] is False
            and result["native_ndu_evaluated"] is False
            and result["candidate_search_performed"] is False
            and result["candidate_adoption_performed"] is False
            and result["incumbent_attempts"] == 1
            and result["complete_agent_costs"] is None and result["future_use_horizon"] is None
            and result["current_provider_invocations"] == result["current_model_tokens"] == 0
            and result["historical_costs_are_not_current_spend"] is True
            and result["original_receipts_authenticated"] is False
            and result["unmeasured_costs"] == contract()["unmeasured_costs"]
            and result["events"] == events,
            "current consumer terminal or economic scope differs")
    require([event["phase"] for event in events] == ["history", "controller", "incumbent", "finalize"],
            "stop consumer action inventory differs")
    cursor, receipts = 0, []
    for number, event in enumerate(events):
        require(strict_json(read_regular(output / f"events/{number:02d}.json")) == event
                and event["index"] == number and event["status"] == "completed"
                and event["budget_expired_during_receipt"] is False
                and event["receipt"] == f"receipts/{number:02d}-{event['phase']}.json"
                and type(event["wall_ns"]) is int and event["wall_ns"] > 0
                and event["start_offset_ns"] == cursor
                and event["end_offset_ns"] - cursor == event["wall_ns"]
                and type(event["nested_operation_wall_ns"]) is int
                and 0 <= event["nested_operation_wall_ns"] <= event["wall_ns"],
                "original current wall interval is not contiguous and complete")
        cursor = event["end_offset_ns"]
        receipt = read_regular(output / event["receipt"])
        require(digest(receipt) == event["receipt_sha256"], "original current action receipt differs")
        receipts.append(strict_json(receipt))
    require(receipts[0] == history and receipts[1] == decision
            and receipts[2]["candidate_search_performed"] is False
            and receipts[2]["candidate_adoption_performed"] is False
            and receipts[2]["attempts"] == 1
            and receipts[3]["candidate_search_performed"] is False
            and receipts[3]["candidate_adoption_performed"] is False
            and receipts[3]["incumbent_attempts"] == 1
            and receipts[3]["owned_cleanup_confirmed"] is True
            and cursor == result["current_observed_outer_wall_ns"] <= BUDGET_NS,
            "current action costs or stopped candidate side effects differ")
    before = read_regular(output / "STATE_BEFORE.json")
    require(before == read_regular(output / "STATE_AFTER.json") == read_regular(output / "state/slot.json")
            and digest(before) == receipts[3]["state_sha256"],
            "actual private incumbent state was changed")
    slot = strict_json(before)
    require(slot == {"schema": SCHEMA + ".private-slot", "generation": 0,
        "artifact_sha256": history["incumbent"]["artifact_sha256"],
        "candidate_search_count": 0, "candidate_adoption_count": 0}, "private slot identity differs")
    report = _verify_child(output, registration, history, receipts[2])
    require(receipts[2]["process"]["wall_ns"] <= events[2]["wall_ns"]
            and report["child_wall_ns"] <= receipts[2]["process"]["wall_ns"],
            "nested current process costs exceed the charged outer interval")
    return {"schema": SCHEMA + ".verdict", "mechanism_complete": True, "policy_status": "HOLD",
        "historical_samples_verified": 124, "fresh_incumbent_full_rax_observations": 1024,
        "candidate_search_performed": False, "candidate_adoption_performed": False,
        "private_incumbent_state_unchanged": True, "owned_process_cleanup_confirmed": True,
        "current_observed_outer_wall_ns": cursor, "current_cost_intervals_reconciled": True,
        "historical_spend_charged_as_current": False, "native_ndu_evaluated": False,
        "economic_benefit_established": False, "real_agent_economic_qualification": "HOLD",
        "original_receipts_authenticated": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    consume = commands.add_parser("run")
    consume.add_argument("--history", type=Path, required=True)
    consume.add_argument("--output", type=Path, required=True)
    replay = commands.add_parser("verify")
    replay.add_argument("--bundle", type=Path, required=True)
    child = commands.add_parser("incumbent-child")
    child.add_argument("--inputs", type=Path, required=True)
    child.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "incumbent-child":
            return incumbent_child(args.inputs, args.output)
        result = (run(args.history, args.output, origin=ENTRY_STARTED_NS) if args.command == "run"
                  else verify(args.bundle))
        print(wire(result).decode())
        return 0 if result.get("mechanism_complete") is True else 2
    except BaseException as error:
        print(wire({"status": "failed", "error": {"type": type(error).__name__, "message": str(error)}}).decode())
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
