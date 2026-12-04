"""Read original independent-audit evidence without renewing business work.

This is a separate, bounded, read-only observation. It starts no MCP, model,
native image, deployment or private publication. It requires already admitted
parent/support readers for the observation interval, and reopens every original
learner/audit owner and content-addressed result. Original 180+3 and cumulative
10-second limits are judged only against their original requests.

TerminalSubmissionReadback deliberately is not ClosedSubmissionSet: post-run
observation can never authorize receiving private inputs. TerminalAuditReadback
does not grant a task label or authenticate a caller-authored judge document.
Its complete original-byte capabilities are for the separately source-bound
converter and trusted judge reader. Missing/unknown process custody remains
unsettled; a known failed audit retains its actual costs and denominator.
"""
from __future__ import annotations

from copy import deepcopy
import ast
from hashlib import sha256
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys
import time

from tools import hia_maintenance_runner as runner
from tools import hia_maintenance_submissions as submissions
from tools import hia_maintenance_audit as producer
from tools import hia_maintenance_audit_runner as audit_runner
from tools import hia_maintenance_publication_owner as publication_owner
from tools import hia_maintenance_audit_loaded as batch_observer
from tools import hia_maintenance_loaded as scalar_observer
from tools import hia_maintenance_provider as provider
from tools import hia_maintenance_mcp as mcp
from tools import hia_maintenance_parent as parent_reader
from tools import hia_maintenance_support as support_reader


SCHEMA = "hepta.hia.maintenance-terminal-audit-readback.v3"
SUBMISSIONS_SCHEMA = "hepta.hia.maintenance-terminal-submissions.v3"
SELF = "tools/hia_maintenance_audit_readback.py"
MAX_OBSERVER_NS = 180_000_000_000
BUSINESS_NS = 180_000_000_000
NATIVE_NS = 10_000_000_000
CLEANUP_NS = 3_000_000_000
_TERMINAL = object()
_COSTS = object()
VARIANTS = submissions.VARIANTS


class UnsettledAudit(ValueError):
    """No complete original chain; partial readback is never a passed audit."""

    def __init__(self, message, *, partial=None):
        super().__init__("E_HIA_MAINTENANCE_AUDIT_READBACK: " + message)
        self.partial = deepcopy(partial or {})


def require(condition, message):
    if not condition:
        raise UnsettledAudit(message)


def integer(value, name, minimum=0, maximum=None):
    require(type(value) is int and value >= minimum
            and (maximum is None or value <= maximum), "exact original integer: " + name)
    return value


def same(left, right):
    return runner.encoded(left) == runner.encoded(right)


def observation_interval(value):
    runner.shape(value, {"origin_ns", "deadline_ns", "boot_id"}, "read-only observation interval")
    now = time.monotonic_ns()
    require(type(value["origin_ns"]) is type(value["deadline_ns"]) is int
            and 0 <= value["origin_ns"] <= now < value["deadline_ns"]
            and 0 < value["deadline_ns"] - value["origin_ns"] <= MAX_OBSERVER_NS
            and type(value["boot_id"]) is str and value["boot_id"] == runner.boot_id(),
            "a separate existing bounded read-only observation interval is required")
    return deepcopy(value)


def json_file(path, readback, *, named=False, maximum=runner.LIMIT, mode=None):
    raw, reference = readback.observed(path, maximum=maximum, mode=mode)
    value = runner.strict_json(raw)
    require(raw == runner.encoded(value) + (b"\n" if named else b""),
            "complete original canonical serialization differs: " + str(path))
    return value, reference, raw


def original_file(path, readback, *, required=True):
    try:
        raw, reference = readback.observed(path, maximum=runner.LIMIT)
    except FileNotFoundError:
        require(not required, "original file is absent: " + str(path))
        return {"path": str(path), "present": False}, None
    return {"path": str(path), "present": True, **runner.pin(raw), "mode": reference["mode"],
            "physical": deepcopy(readback.rows[str(path)]["physical"])}, raw


def complete_original_owner(owner, request_raw, *, maximum_ns, expected_command, expected_cwd,
                            expected_env, directory, original_interval):
    """Pure original request/terminal check; no original process is restarted."""
    request = runner.strict_json(request_raw)
    require(type(request) is dict and type(owner) is dict, "complete original owner documents")
    required = {"schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
                "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
                "implementation_sha256"}
    require(set(request) == required and request["schema"] == owner.get("schema")
            == "hepta.hia.selfhost-process-owner.v1"
            and request["implementation_sha256"] == owner.get("implementation_sha256") == runner.OWNER_SHA256
            and owner.get("request_sha256") == sha256(request_raw).hexdigest(),
            "original owner implementation or complete request bytes differ")
    seconds = request["qualification_seconds"]
    require(type(seconds) in {int, float} and math.isfinite(seconds)
            and 0 < seconds * 1e9 <= maximum_ns
            and type(request["cleanup_seconds"]) is int and request["cleanup_seconds"] == 3
            and same(owner.get("qualification_seconds"), seconds)
            and type(owner.get("cleanup_seconds")) is int and owner["cleanup_seconds"] == 3,
            "original child work or cleanup allowance changed")
    started = integer(request["started_ns"], "owner start")
    deadline = integer(request["deadline_ns"], "owner deadline", started + 1)
    require(deadline - started == int(seconds * 1e9)
            and started >= original_interval["origin_ns"], "original child monotonic interval differs")
    require(same(request["command"], expected_command) and request["cwd"] == str(expected_cwd)
            and same(request["env"], expected_env)
            and request["stdout_path"] == str(directory / "stdout")
            and request["stderr_path"] == str(directory / "stderr")
            and request["receipt_path"] == str(directory / "owner.json"),
            "original child command/source/output binding differs")
    integer(request["parent_pid"], "owner caller pid", 1)
    require(owner.get("parent_pid") == request["parent_pid"]
            and type(owner.get("returncode")) is int
            and owner.get("status") in {"OWNED_PROCESS_COMPLETED", "QUALIFICATION_FAILED", "QUALIFICATION_TIMEOUT"}
            and owner.get("subreaper_enabled") is True and owner.get("event_overflow") is False,
            "original owner is not a settled observed outcome")
    cleanup = owner.get("cleanup")
    require(type(cleanup) is dict and cleanup.get("complete") is True
            and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
            and cleanup.get("deadline_exceeded") is False
            and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == [],
            "original complete descendant cleanup is unresolved")
    cleanup_start = integer(cleanup.get("started_ns"), "cleanup start", started)
    cleanup_ns = integer(cleanup.get("elapsed_ns"), "cleanup duration", maximum=CLEANUP_NS)
    return request, cleanup_start + cleanup_ns


class TerminalSubmissionReadback:
    """Post-run custody only; this type cannot enter the private-input gate."""

    def __init__(self, token, *, public, phase, arms, original_binding, readback, recheck):
        require(token is _TERMINAL, "use the terminal physical submission reader")
        self._public, self._phase, self._arms = deepcopy(public), phase, deepcopy(arms)
        self._original_binding = deepcopy(original_binding)
        self._readback, self._recheck, self._broken = readback, recheck, False

    @property
    def public(self):
        return deepcopy(self._public)

    @property
    def phase(self):
        return self._phase

    @property
    def arms(self):
        return deepcopy(self._arms)

    @property
    def costs(self):
        return {arm: deepcopy(row["costs"]) for arm, row in self._arms.items()}

    @property
    def original_binding(self):
        return deepcopy(self._original_binding)

    def check_files(self):
        require(not self._broken, "terminal submission readback already became unsettled")
        try:
            self._recheck()
            self._readback.terminal()
            require(same(self._readback.binding(), self._original_binding["physical_readback"]),
                    "original four-submission physical binding changed")
            return self.original_binding
        except Exception as error:
            self._broken = True
            if isinstance(error, UnsettledAudit):
                raise
            raise UnsettledAudit("terminal submission reread failed: " + str(error)) from error


def terminal_submissions(plan_path, plan, expected_plan_sha256, task_id, *, study, admission,
                         support, observer, original_audit_interval):
    """Reconstruct the original binding using a new read-only, not business, clock."""
    require(type(admission) is parent_reader.ParentAdmission
            and type(support) is support_reader.SupportedPackage
            and admission._deadline_ns == observer["deadline_ns"], "actual observation parent/support readers required")
    # This reader currently supports the same physical timing host and boot.
    # It does not silently compare monotonic endpoints across a reboot.
    require(original_audit_interval["boot_id"] == observer["boot_id"],
            "cross-boot historical observation is outside this explicit reader profile")
    readback = submissions.Readback(observer["deadline_ns"])
    raw, reference = readback.observed(Path(plan_path))
    require(sha256(raw).hexdigest() == expected_plan_sha256 and same(runner.strict_json(raw), plan),
            "terminal submission plan differs from the actual original bytes")
    parent_binding = admission.check_parent()
    require(sha256(runner.encoded(parent_binding)).hexdigest() == plan["parent"]["binding_sha256"],
            "terminal parent differs from original four submissions")
    support_binding = support.check_files()
    support_raw = readback.read(plan["support"]["manifest"])
    require(runner.encoded(support_binding) == support_raw
            and sha256(support_raw).hexdigest() == plan["support"]["binding_sha256"]
            and support.package_root == Path(plan["support"]["output"]) / "package"
            and support_binding.get("parent_binding_sha256") == plan["parent"]["binding_sha256"],
            "terminal support differs from original four submissions")
    combined = runner.CombinedAdmission(admission, support, plan["study"])
    public, rows = submissions._public_rows(plan, task_id, readback)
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
        require(admission._deadline_ns == observer["deadline_ns"], "read-only observation interval was replaced")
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
        "timing_boot_id": original_audit_interval["boot_id"],
        "audit_deadline_ns": original_audit_interval["deadline_ns"],
        "arms": {arm: {"cell_id": arms[arm]["cell_id"], "status": arms[arm]["status"],
                        "runner_reference": arms[arm]["runner_reference"]} for arm in runner.ARMS},
        "physical_readback": readback.binding(), "all_four_original_submissions_closed": True,
        "private_inputs_read_by_this_reader": False, "independent_task_label": "UNSETTLED",
        "actual_study_decision_or_benefit_qualified": False}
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
    expected_ready = {"schema": "hepta.hia.maintenance-private-input-ready.v3", "task_id": launch["task_id"],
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
            and same(result.get("publication_timing"), audit_runner.publication_timing(started, ended, original_interval)),
            "original publication, complete bytes or reported cost differs")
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


def original_origin(value, launch, interval):
    expected = {"schema": "hepta.hia.maintenance-cell-origin.v3", "cell_id": launch["audit_id"],
        "arm": None, "scope": "independent_audit", "cohort": None, "task_id": launch["task_id"],
        "origin_ns": interval["origin_ns"], "deadline_ns": interval["deadline_ns"],
        "boot_id": interval["boot_id"], "budget": {"wall_ns": BUSINESS_NS, "model_tokens": 0}}
    require(same(value, expected), "original independent phase origin differs")


def checked_elf(raw, kind):
    """Parse supplied ELF geometry as data; never load or execute an image."""
    require(type(raw) is bytes and 64 <= len(raw) <= scalar_observer.MAX_IMAGE
            and raw[:7] == b"\x7fELF\x02\x01\x01", "complete little-endian ELF64 bytes required")
    header = struct.unpack_from("<HHIQQQIHHHHHH", raw, 16)
    etype, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, names = header
    require(etype == kind and machine == 62 and version == 1 and ehsize == 64
            and 0 < shnum <= 4096 and shsize == 64 and 0 < names < shnum
            and 64 <= shoff <= len(raw) and shoff + shnum * shsize <= len(raw),
            "ordinary original x86_64 ELF header/section extent required")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + index * shsize) for index in range(shnum)]
    strings = sections[names]
    require(strings[1] == 3 and strings[4] + strings[5] <= len(raw), "complete ELF section names")
    table = raw[strings[4]:strings[4] + strings[5]]
    named = {}
    for index, row in enumerate(sections):
        require(row[0] < len(table), "ELF section name offset")
        stop = table.find(b"\0", row[0])
        require(stop >= row[0], "terminated ELF section name")
        name = table[row[0]:stop]
        if name:
            require(name not in named, "duplicate original ELF section name")
            named[name] = (index, row)
        if row[1] != 8:
            require(row[4] <= len(raw) and row[4] + row[5] <= len(raw), "whole original ELF section bytes")
    require(b".text" in named, "original ELF text section is absent")
    text_index, text_row = named[b".text"]
    require(text_row[1] == 1 and text_row[2] & 4 and 0 < text_row[5] <= 65536,
            "bounded executable original text section")
    programs = []
    require(phnum <= 256 and (phnum == 0 or phsize == 56 and phoff + phsize * phnum <= len(raw)),
            "complete original ELF program headers")
    for index in range(phnum):
        row = struct.unpack_from("<IIQQQQQQ", raw, phoff + index * phsize)
        if row[0] == 1:
            require(row[2] + row[5] <= len(raw) and row[5] <= row[6], "complete original load segment")
            programs.append(row)
    return {"raw": raw, "sections": sections, "named": named, "text": text_row,
            "text_index": text_index, "programs": programs}


def recorded_mapping(binding, validation, program, obj, final, abi):
    """Cross-read recorded live/RX evidence against the actual complete ELF bytes.

    This does not observe current process memory or replace the original fresh
    checker. Its authority still comes from the exact original observer/owner.
    """
    require(type(validation) is dict and validation.get("ok") is True
            and validation.get("complete") is True and validation.get("status") == "smt_validated"
            and validation.get("core_sha256") == sha256(program).hexdigest()
            and validation.get("input_sha256") == sha256(program).hexdigest()
            and validation.get("function") == abi["function"], "original complete checker did not validate this Core")
    limits = validation.get("unproved_obligations")
    require(type(limits) is list and all(type(row) is dict and set(row) == {"property", "status", "reason"}
            and type(row["reason"]) is str and row["reason"] for row in limits)
            and [(row["property"], row["status"]) for row in limits] == [
                ("complete_x86_hardware_refinement", "unproved"), ("whole_HIA_language_refinement", "unproved"),
                ("foreign_pointer_provenance_and_liveness", "assumed"),
                ("concurrency_signals_faults_and_side_channels", "unproved"), ("execution_authorization", "not_granted")],
            "original finite-checker assumptions/unsupported claims were omitted or upgraded")
    require(type(binding) is dict and binding.get("schema") == "hepta.hia.safe-core-loaded-binding.v1"
            and binding.get("exact_sealed_file_bytes_observed") is True
            and binding.get("exact_live_executable_bytes_observed") is True
            and binding.get("serialized_evidence_is_authority") is False
            and same(binding.get("image_binding"), validation.get("image_binding")),
            "original checker and complete sealed/live mapping differ")
    original, image = checked_elf(obj, 1), checked_elf(final, 3)
    linked, text = binding["image_binding"], image["text"]
    require(type(linked) is dict and linked.get("object_sha256") == sha256(obj).hexdigest()
            and linked.get("final_image_sha256") == sha256(final).hexdigest()
            and linked.get("linked_text_sha256") == sha256(final[text[4]:text[4] + text[5]]).hexdigest()
            and integer(linked.get("linked_text_file_offset"), "linked text offset") == text[4]
            and integer(linked.get("linked_text_vaddr"), "linked text address") == text[3]
            and linked.get("entry_symbol") == abi["function"]
            and linked.get("dynamic_binding") == "NOW", "complete physical object/final/text binding differs")
    offset = integer(linked.get("entry_offset"), "entry offset", maximum=text[5] - 1)
    entry = text[4] + offset
    require(integer(binding.get("entry_file_offset"), "recorded entry offset") == entry,
            "recorded original entry does not name checked text")
    # Independently resolve the exported dynamic symbol from these file bytes.
    exports = []
    for section in image["sections"]:
        if section[1] != 11:
            continue
        require(section[9] == 24 and section[5] % 24 == 0 and section[6] < len(image["sections"]),
                "complete ELF dynamic symbols")
        strings = image["sections"][section[6]]
        require(strings[1] == 3, "ELF symbol string section")
        table = final[strings[4]:strings[4] + strings[5]]
        for position in range(section[4], section[4] + section[5], 24):
            name, info, other, shndx, address, size = struct.unpack_from("<IBBHQQ", final, position)
            require(name < len(table), "dynamic symbol name offset")
            end = table.find(b"\0", name)
            require(end >= name, "dynamic symbol name terminator")
            if table[name:end] == abi["function"].encode():
                exports.append((info, shndx, address, size))
    require(len(exports) == 1 and exports[0][0] == 18 and exports[0][1] == image["text_index"]
            and exports[0][2] == text[3] + offset, "actual ELF export differs from recorded live entry")
    segments = [row for row in image["programs"] if row[1] & 1]
    require(len(segments) == 1 and segments[0][1] == 5, "one complete original RX load segment required")
    segment = segments[0]
    require(0 < segment[5] <= 65536 + 32
            and integer(binding.get("loaded_executable_bytes"), "live executable bytes") == segment[5]
            and binding.get("loaded_executable_sha256") == sha256(final[segment[2]:segment[2] + segment[5]]).hexdigest(),
            "recorded live executable bytes differ from the actual complete ELF range")
    cursor = 0
    ranges = binding.get("executable_ranges")
    require(type(ranges) is list and ranges, "complete original live RX coverage required")
    for row in ranges:
        require(type(row) is dict and set(row) == {"start_offset", "bytes", "file_offset", "permissions"}
                and integer(row["start_offset"], "RX start") == cursor
                and integer(row["file_offset"], "RX file offset") == segment[2] + cursor
                and row["permissions"] == "r-xp", "original RX mapping has a gap, overlap or changed permissions")
        cursor += integer(row["bytes"], "RX size", 1)
    require(cursor == segment[5], "original RX mapping did not cover all executable bytes")
    mapping = binding.get("loaded_mapping")
    require(type(mapping) is dict and mapping.get("schema") == "hepta.native.loaded-symbol-identity.v1"
            and mapping.get("serialized_evidence_is_authority") is False
            and integer(mapping.get("file_bytes"), "sealed image bytes") == len(final)
            and integer(mapping.get("seals"), "seals") & 15 == 15
            and same(mapping.get("symbols"), {abi["function"]: {"file_offset": entry, "permissions": "r-xp"}}),
            "original sealed descriptor or resolved export differs")
    for name in ("device_major", "device_minor", "inode"):
        integer(mapping.get(name), "loaded mapping " + name, 1 if name == "inode" else 0)
    return {"complete_final": runner.pin(final), "complete_object": runner.pin(obj),
            "text": runner.pin(final[text[4]:text[4] + text[5]]),
            "executable": runner.pin(final[segment[2]:segment[2] + segment[5]]), "entry_file_offset": entry,
            "readback_executes_code_or_observes_new_live_memory": False}


def validation_sources(validation, directory, readback, support, *, complete=True):
    """Read every original SMT query and exact captured checker source as data."""
    source = validation.get("source_identity")
    require(type(source) is dict and {"hia_safe_core.py", "hia_safe_core_elf.py", "hia_safe_core_x64.py"} <= set(source),
            "complete original checker source identity is absent")
    for name, expected in source.items():
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9_]+\.py", name), "ordinary captured checker source")
        runner.digest(expected, "original checker source digest")
        raw, unused = readback.observed(support.package_root / "hepta" / name)
        require(sha256(raw).hexdigest() == expected, "actual support checker source changed")
        if name == "hia_safe_core.py":
            # Read literal scope declarations as data from the fully admitted
            # source. Importing it here could select new native helpers, which
            # a terminal reader must never do.
            constants = {}
            for node in ast.parse(raw, filename=name).body:
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    if node.targets[0].id in {"UNPROVED_OBLIGATIONS", "CLAIMS"}:
                        constants[node.targets[0].id] = ast.literal_eval(node.value)
            require(set(constants) == {"UNPROVED_OBLIGATIONS", "CLAIMS"}
                    and same(validation.get("unproved_obligations"), constants["UNPROVED_OBLIGATIONS"])
                    and (not complete or same(validation.get("claims"), constants["CLAIMS"])),
                    "original checker scope is not its complete source declaration")
    obligations = validation.get("obligations")
    require(type(obligations) is list and obligations, "original independent checker queries are absent")
    queries = {}
    for row in obligations:
        require(type(row) is dict and type(row.get("query_file")) is str
                and re.fullmatch(r"[A-Za-z0-9_.-]+\.smt2", row["query_file"])
                and row.get("expected") in {"sat", "unsat"}
                and (not complete or row.get("result") == row["expected"]),
                "original independent obligation is incomplete or unknown")
        raw, reference = readback.observed(directory / row["query_file"], maximum=submissions.OBJECT_LIMIT)
        require(sha256(raw).hexdigest() == row.get("query_sha256"), "complete original SMT formula differs")
        require(row["query_file"] not in queries, "duplicate original SMT obligation")
        queries[row["query_file"]] = reference
    return queries


def workload_receipt(value, cases, repetitions, *, first_ns, deadline_ns, complete_required):
    """Validate reported actual returns, preserving every partial/late receipt."""
    require(type(value) is dict, "original complete call receipt required")
    start = integer(value.get("start_ns"), "call start", first_ns)
    end = integer(value.get("end_ns"), "call end", start)
    count = integer(value.get("native_calls"), "actual returned call count", maximum=len(cases) * repetitions)
    expected = len(cases) * repetitions
    require(integer(value.get("wall_ns"), "call wall") == end - start
            and integer(value.get("expected_native_calls"), "registered call count") == expected
            and integer(value.get("repetitions"), "call repetitions", 1) == repetitions
            and integer(value.get("completed_cases"), "completed cases") == min(count, len(cases))
            and integer(value.get("hashed_results"), "actual result hashes", maximum=count) == count
            and type(value.get("inflight_call_outcome_unknown")) is bool
            and type(value.get("full_workload_completed")) is bool
            and value["full_workload_completed"] == (count == expected and not value["inflight_call_outcome_unknown"])
            and value.get("status") in {"passed", "refused", "timed_out", "unknown"},
            "original call counts, timing or unknown effect changed")
    runner.digest(value.get("output_sequence_sha256"), "actual result sequence")
    mismatches = value.get("mismatch_examples")
    require(type(mismatches) is list and len(mismatches) <= 16, "original mismatch evidence")
    if value["status"] in {"passed", "refused"}:
        require(start < end <= deadline_ns and value["full_workload_completed"] is True
                and not value["inflight_call_outcome_unknown"], "late or partial native work is not a semantic outcome")
        require((value["status"] == "passed") == (not mismatches), "semantic refusal lacks actual returned mismatch")
    if not mismatches:
        checksum = sha256()
        for index in range(count):
            checksum.update(int(cases[index % len(cases)]["expected"]["values"][0]).to_bytes(4, "little"))
        require(value["output_sequence_sha256"] == checksum.hexdigest(), "complete original output sequence differs")
    else:
        for row in mismatches:
            require(type(row) is dict and set(row) == {"repetition", "case", "observed", "expected"},
                    "complete original mismatch row")
            repetition = integer(row["repetition"], "mismatch repetition", maximum=repetitions - 1)
            index = integer(row["case"], "mismatch case", maximum=len(cases) - 1)
            require(repetition * len(cases) + index < count
                    and same(row["expected"], cases[index]["expected"]["values"][0])
                    and not same(row["observed"], row["expected"]), "mismatch is not an actual completed returned call")
    if complete_required:
        require(value["status"] in {"passed", "refused"} and value["full_workload_completed"] is True,
                "unknown, late or missing workload cannot qualify an alternative")
    return {"actual_returned_calls": count, "start_ns": start, "end_ns": end,
            "semantic_outcome": value["status"] if value["status"] in {"passed", "refused"} else None,
            "partial_or_late_receipt_preserved": value["status"] in {"timed_out", "unknown"}}


def native_command(directory, root, study, support, request):
    entry = ("import runpy,sys;source=sys.argv.pop(1);package=sys.argv.pop(1);"
             "module=sys.argv.pop(1);sys.path.insert(0,source);sys.path.insert(0,package);"
             "runpy.run_module(module,run_name='__main__')")
    batch = directory.name == "independent-loaded"
    module = "tools.hia_maintenance_audit_loaded" if batch else "tools.hia_maintenance_loaded"
    command = [sys.executable, "-I", "-B", "-c", entry, str(study.root), str(support.package_root),
               module, "--request", str(directory / "request.json")]
    if batch:
        command += ["--inputs", str(directory / "inputs")]
    command += ["--output", str(directory / "observation")]
    if not batch:
        for option, field in (("program", "program_sha256"), ("object", "object_sha256"), ("final", "final_sha256")):
            command += ["--" + option, str(root / "objects" / request[field])]
    return command


def native_owners(root, names, objects, interval, combined, study, child, audit, observer):
    """Full original child files and process trees; never start a replacement."""
    outcomes = []
    expected_names = [name for name in names if name == "independent-loaded" or re.fullmatch(r"loaded\.[1-9][0-9]*", name)]
    require("selection" not in names and not any(name.startswith("provider.") for name in names),
            "independent audit cannot select a policy or launch a provider")
    ordered = sorted(expected_names, key=lambda name: 0 if name == "independent-loaded" else int(name.split(".")[1]))
    for name in ordered:
        directory = root / name
        members = objects.readback.directory(directory)
        request, request_ref, unused = json_file(directory / "request.json", objects.readback, named=True, mode=0o400)
        (batch_observer if name == "independent-loaded" else scalar_observer).checked_request(request)
        require(request["original_deadline_ns"] == interval["deadline_ns"]
                and request["original_boot_id"] == interval["boot_id"]
                and request["parent_binding_sha256"] == sha256(runner.encoded(combined.binding)).hexdigest()
                and objects.raw(request["parent_binding_sha256"]) == runner.encoded(combined.binding),
                "original native child changed parent or absolute interval")
        owner, owner_ref, owner_raw = json_file(directory / "owner.json", objects.readback, named=True)
        raw, owner_request_ref = objects.readback.observed(directory / "owner.json.request.json")
        original, endpoint = complete_original_owner(owner, raw, maximum_ns=NATIVE_NS,
            expected_command=native_command(directory, root, study, combined.support, request),
            expected_cwd=study.root, expected_env=runner.ENVIRONMENT, directory=directory, original_interval=interval)
        require(original["parent_pid"] == child["child"]["pid"] and endpoint <= observer["origin_ns"],
                "native child is not the original audit descendant or is still running")
        retained = objects.owner_objects.get(owner["request_sha256"], [])
        require(len(retained) == 1, "actual native owner is not fully retained exactly once")
        owner_key, saved = retained[0]
        require(same({key: value for key, value in saved.items() if key not in {"receipt_sha256", "supervisor_returncode"}}, owner)
                and saved.get("receipt_sha256") == sha256(owner_raw).hexdigest()
                and type(saved.get("supervisor_returncode")) is int and saved["supervisor_returncode"] in (0, 1),
                "retained native owner differs from its original physical terminal")
        streams = {}
        for stream in ("stdout", "stderr", "owner.json.stdout.log", "owner.json.stderr.log"):
            unused, streams[stream] = objects.readback.observed(directory / stream)
        files = submissions._ordinary_output_tree(directory, objects.readback)
        observed = observed_ref = None
        if "observation/RESULT.json" in files:
            observed, observed_ref, unused = json_file(directory / "observation/RESULT.json", objects.readback, named=True, mode=0o400)
        outcomes.append({"directory": name, "request": request, "request_reference": request_ref,
            "owner": owner, "owner_reference": owner_ref, "owner_request": original,
            "owner_request_reference": owner_request_ref, "retained_owner_object": owner_key,
            "owner_cleanup_end_ns": endpoint, "streams": streams, "observation": observed,
            "observation_reference": observed_ref, "complete_physical_files": files})
        if audit["status"] == "completed":
            require(owner["status"] == "OWNED_PROCESS_COMPLETED" and type(owner["returncode"]) is int
                    and owner["returncode"] == 0 and owner.get("exit_observed_before_deadline") is True
                    and owner.get("timed_out") is False and observed is not None,
                    "completed audit includes an incomplete or failed original native process")
    return outcomes


def batch_readback(outcome, audit_objects, audit, builds, public, private, environment, support):
    """Read every actual oracle and every chronological four-block ABBA event."""
    return _batch_observation(outcome, audit_objects, audit, builds, public, private,
        environment, support, audit_objects.root / "independent-loaded" / "observation")


def _batch_observation(outcome, audit_objects, audit, builds, public, private, environment, support, root):
    """Pure byte reader shared with explicitly scoped original component controls.

    The public terminal path above fixes the registered original directory.
    This helper never creates a terminal capability or authenticates a parent.
    """
    request, result = outcome["request"], outcome["observation"]
    require(type(result) is dict, "independent native result is absent")
    complete = audit["status"] == "completed"
    root = Path(root)
    objects = submissions.Objects(root, audit_objects.readback)
    expected_variants = [{"id": name, **{key: builds[name]["built"][key] for key in batch_observer.FILES}}
                         for name in VARIANTS]
    repetitions = public["public_workload"]["repetitions"] * public["objective"]["future_workload_batches"]
    require(same(request["variants"], expected_variants)
            and same(request["export_abi"], public["export_abi"])
            and same(request["oracle_cases"], private["oracle_cases"])
            and same(request["workload_cases"], public["public_workload"]["cases"])
            and request["repetitions"] == repetitions
            and request["registration_sha256"] == audit["registration_sha256"]
            and request["submissions_sha256"] == audit["submissions_sha256"]
            and same(request["affinity"], environment["affinity"]), "original independent native request changed domain or workload")
    require(objects.raw(result.get("request_sha256")) == runner.encoded(request)
            and result.get("schema") == batch_observer.SCHEMA
            and result.get("status") in {"completed", "failed"}
            and all(same(result.get(key), request[key]) for key in (
                "parent_binding_sha256", "registration_sha256", "submissions_sha256", "original_deadline_ns",
                "native_deadline_ns", "native_allowance_ns", "affinity"))
            and result.get("boot_id") == request["original_boot_id"]
            and result.get("machine") == environment["isa"] == "x86_64"
            and type(result.get("memory_bytes")) is int and result["memory_bytes"] == 512 << 20
            and result.get("input_sha256") == environment["input_sha256"]
            and result.get("layout_sha256") == environment["layout_sha256"]
            and result.get("oracle_sha256") == sha256(runner.encoded(private["oracle_cases"])).hexdigest()
            and type(result.get("model_calls")) is int and result["model_calls"] == 0
            and result.get("parent_and_submissions_authenticated_by_this_child") is False
            and result.get("normal_generation_lease_path_exercised") is False
            and result.get("resources_closed") is True and result.get("cleanup_errors") == [],
            "original independent observer source/request/resources differ")
    start = integer(result.get("started_ns"), "batch started", outcome["owner_request"]["started_ns"])
    end = integer(result.get("ended_ns"), "batch ended", start, outcome["owner_cleanup_end_ns"])
    require(start < request["native_deadline_ns"] and request["native_deadline_ns"] - start <= request["native_allowance_ns"],
            "original independent native allowance was renewed")
    if complete:
        require(result["status"] == "completed" and end <= request["native_deadline_ns"],
                "failed or late native observation cannot complete an audit")
    variants, seen, total_calls, cursor = [], set(), 0, start
    require(type(result.get("variants")) is list and len(result["variants"]) <= 4,
            "original independent variant count")
    for index, row in enumerate(result["variants"]):
        name = VARIANTS[index]
        require(type(row) is dict and row.get("id") == name
                and same(row.get("subject"), request["variants"][index]), "original independent subject order changed")
        seen.add(name)
        raw_subject = {}
        for field, filename in batch_observer.FILES.items():
            raw_subject[field] = objects.raw(row["subject"][field])
            require(raw_subject[field] == audit_objects.raw(row["subject"][field]), "independent subject differs from actual MCP bytes")
            raw, unused = objects.readback.observed(root.parent / "inputs" / name / filename, mode=0o400)
            require(raw == raw_subject[field], "original native input file changed")
        began = integer(row.get("load_start_ns"), "independent load start", cursor, end)
        validation = None
        details = {"id": name, "subject": deepcopy(row["subject"]), "status": row.get("status")}
        if row.get("validation_sha256") is not None:
            validation = objects.document(row["validation_sha256"])
            details["validation"] = validation
            details["queries"] = validation_sources(validation, root / (name + "-queries"), objects.readback,
                support, complete=complete or row.get("loaded_before_sha256") is not None)
        if row.get("loaded_before_sha256") is not None:
            before = objects.document(row["loaded_before_sha256"])
            details["physical_image_readback"] = recorded_mapping(before, validation,
                raw_subject["program_sha256"], raw_subject["object_sha256"], raw_subject["final_sha256"], request["export_abi"])
            details["loaded_before"] = before
        if row.get("oracle_sha256") is not None:
            oracle = objects.document(row["oracle_sha256"])
            details["oracle"] = oracle
            detail = workload_receipt(oracle, request["oracle_cases"], 1, first_ns=began,
                deadline_ns=request["native_deadline_ns"], complete_required=complete)
            total_calls += detail["actual_returned_calls"]
            cursor = detail["end_ns"]
        if row.get("status") in {"passed", "refused"}:
            require(validation is not None and details.get("loaded_before") is not None and details.get("oracle") is not None
                    and row["status"] == details["oracle"]["status"]
                    and integer(row.get("oracle_native_calls"), "oracle calls") == len(request["oracle_cases"])
                    and integer(row.get("complete_oracle_cases"), "oracle cases") == len(request["oracle_cases"]),
                    "independent pass/refusal lost its complete actual oracle")
            cursor = integer(row.get("load_end_ns"), "independent load end", cursor, request["native_deadline_ns"])
            named, unused, unused_raw = json_file(root / (name + "-checked.json"), objects.readback, named=True, mode=0o400)
            require(same(named, {key: value for key, value in row.items() if key != "loaded_after_sha256"}),
                    "original checked-image named receipt differs")
        elif complete:
            raise UnsettledAudit("unknown independent domain member cannot complete an audit")
        if row.get("loaded_after_sha256") is not None:
            after = objects.document(row["loaded_after_sha256"])
            require(same(after, details.get("loaded_before")), "original live bytes changed after all oracle/ABBA calls")
            details["loaded_after"] = after
        elif complete:
            raise UnsettledAudit("complete independent image lacks final full live-byte readback")
        variants.append(details)
    require(type(result.get("blocks")) is list, "original ABBA blocks are absent")
    blocks, order = [], []
    by_name = {row["id"]: row for row in variants}
    for block in result["blocks"]:
        require(type(block) is dict and set(block) == {"alternative_id", "index", "events"}
                and block["alternative_id"] in VARIANTS[1:] and type(block["events"]) is list
                and len(block["events"]) <= 4, "complete original ABBA block shape")
        name, index = block["alternative_id"], integer(block["index"], "ABBA block", maximum=3)
        require(name in by_name and by_name[name]["status"] == "passed", "timed alternative did not pass the full oracle")
        order.append((name, index))
        expected_order = ("retain", name, name, "retain")
        receipts = []
        for position, entry in enumerate(block["events"]):
            require(type(entry) is dict and set(entry) == {"event", "receipt_sha256", "original_call_receipt_sha256",
                                                        "loaded_bytes_checked_after_call"}, "original ABBA entry shape")
            event = entry["event"]
            identifier = name + ".block." + str(index) + ".call." + str(position)
            actual_name = expected_order[position]
            require(event.get("id") == identifier and event.get("variant_id") == actual_name
                    and event.get("final_sha256") == builds[actual_name]["final"]["sha256"], "original ABBA identity/order changed")
            original = objects.document(entry["original_call_receipt_sha256"])
            require(same(original, {key: value for key, value in event.items()
                                  if key not in {"loaded_before_sha256", "loaded_after_sha256"}}),
                    "original actual call was lost or rewritten by post-call mapping checks")
            named, unused, unused_raw = json_file(root / (identifier + ".call.json"), objects.readback, named=True, mode=0o400)
            require(same(named, original), "original named raw call receipt differs")
            detail = workload_receipt(event, request["workload_cases"], request["repetitions"], first_ns=cursor,
                deadline_ns=request["native_deadline_ns"], complete_required=complete)
            total_calls += detail["actual_returned_calls"]; cursor = detail["end_ns"]
            require(type(entry["loaded_bytes_checked_after_call"]) is bool, "exact post-call live-readback flag")
            if entry["loaded_bytes_checked_after_call"]:
                require(same(objects.document(entry["receipt_sha256"]), event)
                        and same(objects.document(event["loaded_before_sha256"]), by_name[actual_name]["loaded_before"])
                        and same(objects.document(event["loaded_after_sha256"]), by_name[actual_name]["loaded_before"]),
                        "original complete before/after RX bytes differ")
                named, unused, unused_raw = json_file(root / (identifier + ".json"), objects.readback, named=True, mode=0o400)
                require(same(named, event), "original final mapped-call receipt differs")
            else:
                require(entry["receipt_sha256"] is None and not complete,
                        "call without post-execution live readback is not qualified")
            if complete:
                require(event["status"] == "passed", "public ABBA workload did not return all expected values")
            receipts.append({"event": deepcopy(event), "original_call": original, **detail})
        if complete:
            require(len(receipts) == 4, "original ABBA block is incomplete")
        blocks.append({"alternative_id": name, "index": index, "calls": receipts})
    expected_order = [(name, index) for name in VARIANTS[1:] if name in by_name and by_name[name]["status"] == "passed"
                      for index in range(4)]
    require(order == expected_order[:len(order)] and len(order) <= len(expected_order), "original ABBA blocks repeated, omitted or reordered")
    if complete:
        require(seen == set(VARIANTS) and by_name["retain"]["status"] == "passed" and order == expected_order,
                "complete original domain/baseline/four ABBA blocks were not observed")
    require(integer(result.get("native_calls"), "all actual native calls") == total_calls,
            "actual partial or completed native calls were omitted from the original total")
    return {"result": deepcopy(result), "request": deepcopy(request), "variants": variants, "blocks": blocks,
            "complete_objects": deepcopy(objects.inventory), "actual_returned_calls": total_calls,
            "complete_domain_observed": complete, "original_owner_reference": outcome["owner_reference"]}


def scalar_readback(outcome, objects, public, builds, support, environment, *, complete):
    request, result = outcome["request"], outcome["observation"]
    require(type(result) is dict, "original selected-image observation result is absent")
    require(same(request["export_abi"], public["export_abi"])
            and same(request["cases"], public["public_workload"]["cases"])
            and request["repetitions"] == public["public_workload"]["repetitions"] * public["objective"]["future_workload_batches"]
            and same(request["affinity"], environment["affinity"]), "original recovery changed complete workload or CPU affinity")
    subjects = [name for name, row in builds.items() if all(row["built"][key] == request[key]
                for key in ("program_sha256", "object_sha256", "final_sha256"))]
    require(len(subjects) == 1, "original selected-image use does not name an exact domain member")
    subject = {key: request[key] for key in ("program_sha256", "object_sha256", "final_sha256")}
    require(result.get("schema") == scalar_observer.SCHEMA and result.get("request_sha256") == sha256(runner.encoded(request)).hexdigest()
            and same(result.get("subject"), subject)
            and result.get("parent_binding_sha256") == request["parent_binding_sha256"]
            and result.get("mcp_adoption_receipt_sha256") == request["mcp_adoption_receipt_sha256"]
            and result.get("original_deadline_ns") == request["original_deadline_ns"]
            and result.get("boot_id") == request["original_boot_id"] and result.get("machine") == environment["isa"]
            and same(result.get("affinity"), environment["affinity"])
            and result.get("input_sha256") == environment["input_sha256"]
            and result.get("layout_sha256") == environment["layout_sha256"]
            and result.get("resources_closed") is True and result.get("adoption_authenticated_by_this_observer") is False
            and result.get("normal_generation_lease_path_exercised") is False
            and type(result.get("memory_bytes")) is int and result["memory_bytes"] == 512 << 20
            and type(result.get("native_wall_limit_ns")) is int and result["native_wall_limit_ns"] == NATIVE_NS,
            "original loaded-use source, bytes, environment or resources differ")
    start = integer(result.get("started_ns"), "scalar start", outcome["owner_request"]["started_ns"])
    end = integer(result.get("ended_ns"), "scalar end", start, outcome["owner_cleanup_end_ns"])
    require(integer(result.get("effective_native_deadline_ns"), "actual native scalar deadline")
            == min(start + NATIVE_NS, request["original_deadline_ns"])
            and end <= result["effective_native_deadline_ns"], "original scalar native interval was renewed or exceeded")
    observation = objects.root / outcome["directory"] / "observation"
    raw_subject = {}
    for field, filename in batch_observer.FILES.items():
        raw, unused = objects.readback.observed(observation / filename, mode=0o400)
        require(raw == objects.raw(request[field]), "original scalar artifact file differs from MCP bytes")
        raw_subject[field] = raw
    stored_request, unused, unused_raw = json_file(observation / "REQUEST.json", objects.readback, named=True, mode=0o400)
    validation, unused, unused_raw = json_file(observation / "VALIDATION.json", objects.readback, named=True, mode=0o400)
    require(same(stored_request, request) and same(validation, result.get("validation")), "original scalar request/checker receipt changed")
    mapping = recorded_mapping(result.get("loaded_before"), validation, raw_subject["program_sha256"],
        raw_subject["object_sha256"], raw_subject["final_sha256"], request["export_abi"])
    require(same(result.get("loaded_before"), result.get("loaded_after")), "original actual executable bytes changed during scalar use")
    queries = validation_sources(validation, observation / "queries", objects.readback, support)
    count = len(request["cases"]) * request["repetitions"]
    started = integer(result.get("call_started_ns"), "scalar call start", start, end)
    ended = integer(result.get("call_ended_ns"), "scalar call end", started, end)
    require(integer(result.get("native_calls"), "scalar calls") == count
            and integer(result.get("call_loop_wall_ns"), "scalar loop cost") == ended - started
            and result.get("native_function_invoked") is True, "actual original use did not complete its registered calls")
    checksum = sha256()
    for index in range(count):
        checksum.update(int(request["cases"][index % len(request["cases"])]["expected"]["values"][0]).to_bytes(4, "little"))
    if complete:
        require(result.get("status") == "passed" and result.get("finite_cases_passed") is True
                and result.get("mismatch_examples") == [] and result.get("output_sequence_sha256") == checksum.hexdigest(),
                "actual original scalar use failed its complete expected outputs")
    return {"variant_id": subjects[0], "result": deepcopy(result), "request": deepcopy(request),
            "complete_object_readback": mapping, "queries": queries,
            "original_owner_reference": outcome["owner_reference"]}


def retained_native_files(audit, objects, native):
    batch = next((row for row in native if row["directory"] == "independent-loaded"), None)
    if batch is None:
        return []
    document, unused, unused_raw = json_file(objects.root / "AUDIT-NATIVE-OUTPUTS.json", objects.readback,
                                           named=True, mode=0o400)
    require(type(document) is list, "original native output retention is absent")
    expected = {str(objects.root / batch["directory"] / name): reference
                for name, reference in batch["complete_physical_files"].items()}
    found = set()
    for row in document:
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "object_sha256"}
                and row["path"] in expected and row["path"] not in found
                and row["object_sha256"] == row["sha256"]
                and same({key: row[key] for key in ("bytes", "sha256")},
                         {key: expected[row["path"]][key] for key in ("bytes", "sha256")}),
                "retained native output was omitted, replaced or duplicated")
        physical, unused = objects.readback.observed(row["path"], maximum=max(1, row["bytes"]),
                                                   mode=expected[row["path"]]["mode"])
        require(objects.raw(row["object_sha256"]) == physical,
                "original retained and physical native outputs disagree")
        found.add(row["path"])
    require(found == set(expected), "original native retention omitted an actual file")
    if audit.get("native_observation") is not None:
        reported = audit["native_observation"]
        require(same(reported.get("outputs"), document) and same(reported.get("result"), batch["observation"])
                and objects.raw(reported["result_sha256"]) == objects.readback.read(batch["observation_reference"])
                and reported["owner_sha256"] == batch["retained_owner_object"],
                "audit summary changed the original native report/owner")
    return document


def transition_readback(audit, objects, protocol, builds, scalar, interval):
    """Bind actual deployment/replay/rollback receipts to the same MCP chain."""
    terminal = protocol["terminal_requests"]
    def responses(tool, value):
        return [row for row in terminal if row["tool"] == tool and same(row["response"], value)]

    by_observation = {row["result"]["request_sha256"]: row for row in scalar}
    used = set()
    def use(value, expected):
        require(type(value) is dict and type(value.get("observation")) is dict,
                "original use receipt is absent")
        observed = value["observation"]
        found = by_observation.get(observed.get("request_sha256"))
        require(found is not None and found["variant_id"] == expected and same(found["result"], observed)
                and found["result"]["request_sha256"] not in used,
                "actual restart/rollback use does not name its unique original child")
        raw = objects.raw(value["observation_sha256"])
        require(raw == runner.encoded(observed) + b"\n", "retained complete use report changed")
        original_owner = objects.document(value["owner_receipt_sha256"])
        require(original_owner.get("receipt_sha256") == found["original_owner_reference"]["sha256"],
                "actual use names a different original owner")
        used.add(observed["request_sha256"])
        return found

    transitions = audit.get("transition_events")
    require(type(transitions) is list, "original transition observations are absent")
    cursor, observed_events = interval["origin_ns"], []
    initial = None
    for row in transitions:
        require(type(row) is dict and row.get("variant_id") in builds and row.get("kind") in {"deployment", "recovery"}
                and row.get("id") == row["variant_id"] + "." + row["kind"]
                and row.get("artifact_sha256") == builds[row["variant_id"]]["final"]["sha256"],
                "original transition identity changed")
        start = integer(row.get("start_ns"), "transition start", cursor)
        end = integer(row.get("end_ns"), "transition end", start)
        cursor = end
        if row.get("status") != "completed":
            require(audit["status"] != "completed" and row.get("status") == "unknown",
                    "an incomplete transition cannot complete an audit")
            if row.get("actual_return_receipt_sha256") is not None:
                objects.document(row["actual_return_receipt_sha256"])
            observed_events.append(deepcopy(row))
            continue
        require(start < end <= interval["deadline_ns"]
                and row.get("receipt_sha256") == row.get("actual_return_receipt_sha256"),
                "late transition cannot be a passed deployment/recovery")
        value = objects.document(row["receipt_sha256"])
        variant = row["variant_id"]
        if row["kind"] == "deployment":
            require(type(value) is dict and {"arguments", "response", "receipt"} == set(value)
                    and responses("hia_adopt", value["response"])
                    and any(same(item["arguments"], value["arguments"]) for item in responses("hia_adopt", value["response"]))
                    and same(value["response"]["result"]["active_artifact"], builds[variant]["built"]["emitted"]["native_artifact"]),
                    "original deployment is not an actual same-artifact MCP response")
            raw = submissions._artifact(value["response"]["result"]["adoption_receipt"], objects)
            require(same(runner.strict_json(raw), value["receipt"]), "complete adoption receipt differs")
        else:
            require(same(audit.get("recoveries", {}).get(variant), value)
                    and responses("hia_adopt", value.get("replayed_adoption"))
                    and responses("hia_rollback", value.get("rollback")), "actual MCP recovery is missing from its original journal")
            replay, rolled = value["replayed_adoption"], value["rollback"]
            require(same(replay["result"]["active_artifact"], builds[variant]["built"]["emitted"]["native_artifact"])
                    and same(rolled["result"]["active_artifact"], builds["retain"]["built"]["emitted"]["native_artifact"])
                    and same(value.get("terminal_active_artifact"), rolled["result"]["active_artifact"])
                    and rolled["result"]["past_effects_reversed"] is False
                    and value.get("selected_decision_image_is_preserved_before_registered_rollback") is True,
                    "recovery did not use the selected image and restore exact original bytes")
            raw = submissions._artifact(rolled["result"]["rollback_receipt"], objects)
            require(same(runner.strict_json(raw), value["rollback_receipt"]), "complete actual rollback receipt changed")
            selected = use(value["selected_use_after_restart"], variant)
            original = use(value["original_use_after_rollback"], "retain")
            for loaded in (selected, original):
                require(start <= loaded["result"]["started_ns"] < loaded["result"]["ended_ns"] <= end,
                        "actual recovery use is outside its original operation")
            require(selected["request"]["mcp_adoption_receipt_sha256"] == replay["result"]["adoption_receipt"]["sha256"],
                    "selected use changed the actual replayed adoption receipt")
            baseline_receipt = original["request"]["mcp_adoption_receipt_sha256"]
            if initial is None:
                initial = baseline_receipt
            require(initial == baseline_receipt and any(item["tool"] == "hia_adopt"
                and item["response"].get("result", {}).get("adoption_receipt", {}).get("sha256") == initial
                and same(item["response"]["result"].get("active_artifact"), builds["retain"]["built"]["emitted"]["native_artifact"])
                for item in terminal), "original rollback use lost its initial same-image adoption")
        observed_events.append({**deepcopy(row), "original_value": value})
    if audit["status"] == "completed":
        native = audit["native_observation"]["result"]
        passed = [row["id"] for row in native["variants"] if row["id"] != "retain" and row["status"] == "passed"]
        expected = [("retain", "recovery")] + [(name, kind) for name in passed for kind in ("deployment", "recovery")]
        require([(row["variant_id"], row["kind"]) for row in observed_events] == expected
                and len(used) == len(scalar) == 2 * (1 + len(passed)),
                "complete actual deployment/recovery domain or uses were omitted")
        for row in native["variants"][1:]:
            if row["status"] == "refused":
                require(same(audit["recoveries"].get(row["id"]), {
                    "status": "not_required", "reason": "definitive independent oracle refusal"}),
                    "definitive actual refusal was changed to a recovery pass")
    return observed_events


def native_costs(audit, events, objects, outcomes):
    """Reconcile complete originals; overlapping nested costs stay nested."""
    public_cost, native_cost, counted = 0, 0, set()
    for event in events:
        value = event.get("output")
        if event["phase"] == "evaluation" and type(value) is dict and "full_cost_ledger" in value:
            original = runner.strict_json(submissions._artifact(value["full_cost_ledger"], objects))
            cost = original.get("native_child_wall_ns")
            require(type(cost) is str and re.fullmatch(r"0|[1-9][0-9]{0,19}", cost)
                    and value.get("termination_confirmed") is True and value.get("report_complete") is True,
                    "actual public native measurement cost is unresolved")
            public_cost += integer(int(cost), "native MCP measurement", maximum=(1 << 63) - 1)
        if type(value) is not dict:
            continue
        key = value.get("owner_receipt_sha256", value.get("owner_sha256"))
        if key is None:
            continue
        matches = [row for row in outcomes if row["retained_owner_object"] == key]
        require(len(matches) == 1 and key not in counted, "original native cost owner was omitted or double charged")
        owner = matches[0]
        elapsed = integer(value.get("observed_outer_wall_ns"), "original owned native outer wall")
        lower = owner["owner_cleanup_end_ns"] - owner["owner_request"]["started_ns"]
        require(lower <= elapsed <= event["wall_ns"], "original owned native duration is not inside its actual phase")
        native_cost += elapsed
        counted.add(key)
    actual = integer(audit.get("native_work_ns"), "complete reported native work")
    complete = audit["status"] == "completed"
    if complete:
        require(counted == {row["retained_owner_object"] for row in outcomes}
                and actual == public_cost + native_cost <= NATIVE_NS,
                "original cumulative native cost omitted, renewed or double charged an actual operation")
    else:
        require(actual >= public_cost + native_cost, "failed audit erased already completed native costs")
    return {"reported_complete_native_work_ns": actual, "original_public_measurements_ns": public_cost,
            "original_owned_native_outer_wall_ns": native_cost, "all_components_reconciled": complete,
            "not_added_again_to_contiguous_audit_wall": True}


class TerminalAuditReadback:
    """Closed original physical evidence; no business/private publication API."""

    def __init__(self, token, *, document, original_objects, original_refs, readback, recheck, observer, measurements,
                 submission_readback=None):
        require(token is _TERMINAL, "use the independent physical terminal audit reader")
        self._document, self._refs = deepcopy(document), deepcopy(original_refs)
        self._objects = deepcopy(original_objects)
        self._readback, self._recheck, self._observer = readback, recheck, deepcopy(observer)
        self._file_readers = {path: readback for path in readback.rows}
        if submission_readback is not None:
            for path, row in submission_readback.rows.items():
                require(path not in readback.rows or same(row, readback.rows[path]),
                        "audit and learner readback disagree on one original physical file")
                self._file_readers[path] = submission_readback
        self._measurements, self._broken = deepcopy(measurements), False

    @property
    def binding(self):
        return deepcopy(self._document["binding"])

    @property
    def public(self):
        return deepcopy(self._document["public"])

    @property
    def phase(self):
        return self._document["phase"]

    @property
    def arms(self):
        return deepcopy(self._document["submissions"]["arms"])

    @property
    def audit(self):
        return deepcopy(self._document["audit"])

    @property
    def registration(self):
        return deepcopy(self._document.get("registration"))

    @property
    def check_sets(self):
        return deepcopy(self._document.get("check_sets"))

    @property
    def preparation(self):
        return deepcopy(self._document.get("shared_preparation"))

    @property
    def native(self):
        return deepcopy(self._document.get("native"))

    @property
    def transitions(self):
        return deepcopy(self._document.get("transitions"))

    @property
    def costs(self):
        value = deepcopy(self._document["costs"])
        value["post_run_readonly_observation"] = {"interval": deepcopy(self._observer),
            "operations": deepcopy(self._measurements), "new_business_work": False,
            "original_business_allowance_renewed": False, "must_be_included_in_total_economic_cost": True,
            "caller_final_serialization_and_owner_costs_are_not_implied": True}
        return value

    @property
    def physical_receipts_complete(self):
        return self._document["physical_receipts_complete"] is True and not self._broken

    def check_files(self):
        require(not self._broken, "terminal audit readback already became unsettled")
        started = time.monotonic_ns()
        success = False
        try:
            self._recheck()
            self._readback.terminal()
            require(same(self._readback.binding(), self._document["binding"]["physical_readback"]),
                    "complete original audit file/directory custody changed")
            success = True
            return self.binding
        except BaseException as error:
            self._broken = True
            if isinstance(error, UnsettledAudit):
                raise
            raise UnsettledAudit("complete terminal audit reread failed: " + str(error), partial=self.costs) from error
        finally:
            end = time.monotonic_ns()
            self._measurements.append({"operation": "complete_terminal_reread", "start_ns": started,
                "end_ns": end, "wall_ns": end - started, "complete": success})

    def ref_bytes(self, reference):
        require(not self._broken and type(reference) is dict and reference.get("path") in self._refs
                and same(reference, self._refs[reference["path"]]), "only captured complete original bytes may be read")
        started = time.monotonic_ns()
        success = False
        try:
            selected = self._file_readers[reference["path"]]
            raw, found = selected.observed(reference["path"], maximum=max(1, reference["bytes"]), mode=reference["mode"])
            require(same(found, reference), "captured original bytes changed")
            success = True
            return raw
        except BaseException:
            self._broken = True
            raise
        finally:
            ended = time.monotonic_ns()
            self._measurements.append({"operation": "read_original_bytes", "start_ns": started,
                "end_ns": ended, "wall_ns": ended - started, "complete": success})

    def object_bytes(self, digest):
        require(type(digest) is str and digest in self._objects, "only actual retained original objects are available")
        return self.ref_bytes(self._objects[digest])


AUDIT_ORIGINAL_FILES = ("owner.json", "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
    "child.stdout", "child.stderr", "CHILD-START.json", "CHILD-RESULT.json", "audit/AUDIT-RESULT.json",
    "audit/CELL-ORIGIN.json", "PUBLISHER-ATTEMPT.json", "PUBLISHER-RESULT.json")


def original_audit(output, plan, plan_reference, launch_sha256, study, readback, observer):
    """Full immutable runner/owner/child originals, not summary status alone."""
    launch, launch_ref, launch_raw = json_file(output / "LAUNCH.json", readback, mode=0o400)
    require(launch_ref["sha256"] == launch_sha256 and same(launch.get("plan"), plan_reference),
            "externally selected original audit launch changed")
    self_raw, unused = runner.source_bytes(study.root, audit_runner.SELF, study.files[audit_runner.SELF])
    packet = {"plan": plan_reference["path"], "plan_sha256": plan_reference["sha256"],
              "task_id": launch["task_id"], "output": str(output), "launch_sha256": launch_sha256}
    checked, captured, command = audit_runner.checked_launch(runner, plan, packet, self_raw)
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
    require(audit_runner.classify(runner, owner, raw["owner.json.request.json"], child, audit) == result["status"],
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
    binding = admission.binding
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
    return {"hepta_source": binding["sources"]["hepta"]["commit"], "hepta_tree": binding["sources"]["hepta"]["tree"],
        "runtime_source": binding["sources"]["runtime"]["commit"], "runtime_tree": binding["sources"]["runtime"]["tree"],
        "catalog_sha256": binding["catalog"]["sha256"], "package_sha256": distribution["package_sha256"],
        "compiler_sha256": sha256(compiler).hexdigest(), "checker_sha256": sha256(checker).hexdigest(),
        "installation_sha256": sha256(runner.encoded(binding["installed_binding"])).hexdigest(),
        "source_inventory_sha256": outer["complete_source_inventory"]["sha256"],
        "acceptance_sha256": binding["acceptance_report"]["sha256"]}


PUBLICATION_ORIGINAL_FILES = ("PUBLISHER-PREPARATION.json", "PUBLISHER-LAUNCH.json", "PUBLISHER-ATTEMPT.json",
    "PUBLISHER-RESULT.json", "publisher-owner/owner.json", "publisher-owner/owner.json.request.json",
    "publisher-owner/owner.json.stdout.log", "publisher-owner/owner.json.stderr.log",
    "publisher-owner/stdout", "publisher-owner/stderr", "publisher-owner/INPUT.json", "private/INPUT.json")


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
            and same(terminal.get("publication_timing"), audit_runner.publication_timing(actual_start, end, interval)),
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
        require(type(admission) is parent_reader.ParentAdmission and type(support) is support_reader.SupportedPackage
                and type(admission._deadline_ns) is int and admission._deadline_ns == observer["deadline_ns"],
                "actual same-interval parent/support physical readers are required")
        runner.digest(expected_launch_sha256, "externally pinned original audit launch")
        readback = submissions.Readback(observer["deadline_ns"])
        plan_path = runner.physical_path(str(plan_path), "original frozen plan")
        plan_raw, plan_reference = readback.observed(plan_path)
        plan = runner.validate_plan(plan_raw, expected_plan_sha256)
        study = runner.Study(plan["study"])
        modules = ((sys.modules[__name__], SELF), (runner, runner.SELF), (submissions, submissions.SELF),
            (producer, producer.SELF), (audit_runner, audit_runner.SELF),
            (publication_owner, audit_runner.PUBLICATION_OWNER),
            (batch_observer, "tools/hia_maintenance_audit_loaded.py"),
            (scalar_observer, "tools/hia_maintenance_loaded.py"), (provider, "tools/hia_maintenance_provider.py"),
            (producer.judge, "tools/hia_maintenance_judge.py"),
            (mcp, "tools/hia_maintenance_mcp.py"), (parent_reader, "tools/hia_maintenance_parent.py"),
            (support_reader, "tools/hia_maintenance_support.py"))
        for module, name in modules:
            require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                    "terminal reader or original observer is not the exact frozen study source")
            runner.source_bytes(study.root, name, study.files[name])
        runner.protocol_admission(study, plan, parent_reader)
        readback.verify_file(plan["provider"]["binary"])
        require(all(same(admission._request.get(key), plan["parent"][key]) for key in (
            "runtime_source", "hepta_source", "campaign", "outer_sha256")), "actual parent reader selected another pair")
        output = audit_runner.output_path(runner, plan, task_id)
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
            objects = submissions.Objects(root, readback)
            object_inventory.update(objects.inventory)
            costs = audit["costs"]
            require(costs.get("scope") == "independent_audit" and costs.get("cohort") is None
                    and integer(costs.get("known_model_tokens"), "audit model usage") == 0
                    and integer(costs.get("original_deadline_ns"), "audit original cost deadline") == original_interval["deadline_ns"],
                    "independent audit changed scope, cohort or original cost interval")
            events = submissions._phase_ledger({"cell_id": audit["audit_id"], "costs": costs}, objects, origin)
            require(all(row["phase"] != "model" for row in events)
                    and original_interval["origin_ns"] + costs["measured_wall_ns"] <= originals["owner_end_ns"],
                    "original audit phase is outside its observed owner")
            protocol = submissions._mcp_journal(root, audit, origin, combined, readback)
            require(protocol["wire_calls"] <= 192, "original audit exceeded its registered MCP call budget")
            native = native_owners(root, names, objects, original_interval, combined, study, originals["child"], audit, observer)
            document["native"] = {"original_owners": native, "batch": None, "uses": []}
            document["phase_receipts"], document["mcp"] = events, protocol
            document["costs"]["audit"].update(contiguous_phase_wall_ns=costs["measured_wall_ns"], known_model_tokens=0,
                native=native_costs(audit, events, objects, native))
            all_files = submissions._ordinary_output_tree(root, readback)
            if audit.get("all_four_original_submissions_closed") is True:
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
                builds = {name: submissions._build(key, objects, public) for name, key in audit.get("builds", {}).items()}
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
            require(admission._deadline_ns == observer["deadline_ns"] and runner.boot_id() == observer["boot_id"],
                    "read-only observer changed its own interval or timing boot")
            terminal.check_files(); combined.check_parent(); study.check()
            readback.before()

        recheck(); readback.terminal()
        document["binding"] = {"schema": SCHEMA, "plan": plan_reference, "task_id": task_id, "phase": terminal.phase,
            "original_audit_launch": originals["launch_reference"], "original_audit_runner": originals["result_reference"],
            "original_audit_interval": original_interval, "study": deepcopy(plan["study"]),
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


class _PrefixObjects:
    """Read immutable referenced objects without freezing a growing directory."""

    def __init__(self, root, readback):
        self.root, self.readback, self.inventory = Path(root), readback, {}

    def raw(self, key):
        runner.digest(key, "original cost-prefix object")
        require(len(self.inventory) < submissions.OBJECT_COUNT or key in self.inventory,
                "cost-prefix object count exceeded")
        raw, reference = self.readback.observed(self.root / "objects" / key,
            maximum=submissions.OBJECT_LIMIT, mode=0o400)
        require(sha256(raw).hexdigest() == key, "original immutable cost object changed")
        self.inventory[key] = reference
        return raw

    def document(self, key):
        return runner.canonical(self.raw(key), key, "original cost-prefix object")


def _cost_snapshot(path, snapshots, *, maximum=runner.LIMIT):
    """Record complete bytes observed now; EOF here is not process EOF.

    These snapshots never join the immutable receipt capability. An in-flight
    stream may grow after this observation without erasing another arm's
    settled costs. Only separately verified settled turns grant known tokens.
    """
    sampled = time.monotonic_ns()
    try:
        raw, physical = runner.read_regular(path, maximum)
    except (OSError, ValueError) as error:
        return {"path": str(path), "captured": False, "observed_ns": sampled,
                "reason": type(error).__name__}
    reference = {"path": str(path), **runner.pin(raw), "mode": stat.S_IMODE(physical[2])}
    snapshots[(reference["path"], reference["sha256"])] = (deepcopy(reference), raw)
    return {"reference": reference, "physical": physical, "captured": True,
            "observed_ns": sampled, "process_eof_or_settlement_established": False,
            "mutable_after_observation": True, "cost_authentication_granted": False}


def _prefix_phase(root, number, cell_id, origin, cursor, objects):
    identity = "event." + str(number).zfill(4)
    named, unused, unused_raw = json_file(root / (identity + ".intent.json"),
        objects.readback, named=True, mode=0o400)
    require(type(named) is dict and set(named) == {"intent_sha256"}, "original prefix intent shape")
    intent = objects.document(named["intent_sha256"])
    require(type(intent) is dict and set(intent) == {"schema", "cell_id", "id", "phase", "label",
        "start_offset_ns", "operation_start_offset_ns", "original_deadline_ns"}
        and intent["schema"] == "hepta.hia.maintenance-phase-intent.v3"
        and intent["cell_id"] == cell_id and intent["id"] == identity
        and intent["phase"] in {"setup", "discovery", "model", "search", "verification", "emission",
            "evaluation", "controller", "adoption", "downstream_use", "recovery", "cleanup"}
        and type(intent["label"]) is str and 1 <= len(intent["label"].encode()) <= 512
        and integer(intent["original_deadline_ns"], "prefix original deadline") == origin["deadline_ns"]
        and integer(intent["start_offset_ns"], "prefix start") == cursor,
        "original prefix intent changed task, order or clock")
    operation = integer(intent["operation_start_offset_ns"], "prefix operation start", cursor)
    named_result = root / (identity + ".result.json")
    if not os.path.lexists(named_result):
        return {"intent": intent, "intent_sha256": named["intent_sha256"], "result": None}
    result, unused, unused_raw = json_file(named_result, objects.readback, named=True, mode=0o400)
    require(type(result) is dict and set(result) == {"receipt_sha256"}, "original prefix result shape")
    event = objects.document(result["receipt_sha256"])
    require(type(event) is dict and set(event) == {"schema", "cell_id", "id", "phase", "label",
        "start_offset_ns", "operation_start_offset_ns", "original_deadline_ns", "intent_sha256", "status",
        "end_offset_ns", "wall_ns", "model_tokens", "output", "error", "nested_timings_charged_separately"}
        and event["schema"] == "hepta.hia.maintenance-phase-result.v3"
        and event["intent_sha256"] == named["intent_sha256"]
        and all(same(event[key], value) for key, value in intent.items() if key != "schema")
        and event["status"] in {"completed", "rejected", "failed", "timed_out", "unknown"}
        and event["nested_timings_charged_separately"] is False, "original prefix result differs from its intent")
    end = integer(event["end_offset_ns"], "prefix end", operation)
    require(integer(event["wall_ns"], "prefix wall") == end - cursor
        and origin["origin_ns"] + end <= time.monotonic_ns()
        and (event["model_tokens"] is None or type(event["model_tokens"]) is int and event["model_tokens"] >= 0)
        and (event["phase"] == "model" or event["model_tokens"] == 0), "original prefix wall or token type differs")
    return {"intent": intent, "intent_sha256": named["intent_sha256"],
            "result": event, "receipt_sha256": result["receipt_sha256"]}


def _prefix_provider(root, row, plan, public, grammar, origin, event, number, charged, objects, calibration):
    """Authorize one settled original five-counter turn, never an active stream."""
    actual = event["output"]
    require(type(actual) is dict and actual.get("provider_process_and_usage_settled") is True
        and event["error"] is None and event["status"] in {"completed", "rejected", "failed"},
        "in-flight provider phase cannot grant known usage")
    objects.readback.verify_file(plan["provider"]["binary"])
    key = sha256(runner.encoded(actual)).hexdigest()
    require(objects.raw(key) == runner.encoded(actual), "original provider receipt object is missing")
    turn = {"index": number, "receipt_sha256": key, "receipt": actual}
    count = runner.calibration_turn(root, turn, number, public, grammar, plan, provider, objects.readback,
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
                "plan": plan_reference, "boot_id": runner.boot_id(), "child_environment": runner.ENVIRONMENT}.items()),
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
                for filename in ("PROCESS.json", "stdin.raw", "stdout.raw", "stderr.raw"):
                    prefix["volatile_snapshots"].append(_cost_snapshot(
                        root / ("provider." + str(model_number + 1)) / "transport" / filename,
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
                try:
                    if calibration is None:
                        if row["phase"] == "heldout":
                            calibration, prefix["calibration_binding"] = runner.calibrations(
                                row["calibration"], row["arm"], plan, provider, readback)
                        else:
                            require(row["calibration"] == [], "calibration prefix received foreign feedback")
                            calibration, prefix["calibration_binding"] = [], []
                    turn = _prefix_provider(root, row, plan, public, grammar, origin, event,
                        model_number, charged, objects, calibration)
                except (OSError, ValueError, TypeError, KeyError, UnicodeError):
                    # A claimed-settled but still growing PROCESS/raw stream
                    # must not become immutable authority after a failed read.
                    readback.rows, readback.directories = before_rows, before_directories
                    readback._streamed = before_streamed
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


class TaskCostReadback:
    """Cost-only original evidence; cannot enter private/audit/judge gates."""

    def __init__(self, token, *, document, readbacks, recheck, observer, snapshots, measurements):
        require(token is _COSTS, "use the original physical task-cost reader")
        self._document, self._readbacks, self._recheck = deepcopy(document), list(readbacks), recheck
        self._observer, self._snapshots = deepcopy(observer), deepcopy(snapshots)
        self._measurements, self._broken = deepcopy(measurements), False
        self._refs, self._files = {}, {}
        for rb in self._readbacks:
            for path, row in rb.rows.items():
                require(path not in self._refs or same(self._refs[path], row["reference"]),
                        "cost-only original readers disagree about one file")
                self._refs[path], self._files[path] = deepcopy(row["reference"]), rb

    @property
    def binding(self): return deepcopy(self._document["binding"])
    @property
    def public(self): return deepcopy(self._document["public"])
    @property
    def phase(self): return self._document["phase"]
    @property
    def arms(self): return deepcopy(self._document["arms"])
    @property
    def preparation(self): return deepcopy(self._document["preparation"])
    @property
    def costs(self):
        result = deepcopy(self._document["costs"])
        result["post_run_readonly_observation"] = {"interval": deepcopy(self._observer),
            "operations": deepcopy(self._measurements), "new_business_work": False,
            "original_business_allowance_renewed": False, "must_be_included_in_total_economic_cost": True,
            "caller_final_serialization_and_owner_costs_are_not_implied": True}
        return result

    def check_files(self):
        require(not self._broken, "cost readback already became unsettled")
        started, complete = time.monotonic_ns(), False
        try:
            self._recheck()
            for rb in self._readbacks: rb.terminal()
            require(same([rb.binding() for rb in self._readbacks], self._document["binding"]["physical_readbacks"]),
                    "settled original cost files changed")
            complete = True
            return self.binding
        except BaseException:
            self._broken = True
            raise
        finally:
            ended = time.monotonic_ns()
            self._measurements.append({"operation": "complete_immutable_cost_reread", "start_ns": started,
                "end_ns": ended, "wall_ns": ended - started, "complete": complete})

    def ref_bytes(self, reference):
        require(not self._broken and type(reference) is dict and reference.get("path") in self._refs
                and same(reference, self._refs[reference["path"]]), "only immutable original cost references may be read")
        started, complete = time.monotonic_ns(), False
        try:
            raw, found = self._files[reference["path"]].observed(reference["path"],
                maximum=max(1, reference["bytes"]), mode=reference["mode"])
            require(same(found, reference), "original cost file changed")
            complete = True
            return raw
        except BaseException:
            self._broken = True
            raise
        finally:
            ended = time.monotonic_ns()
            self._measurements.append({"operation": "read_original_cost_bytes", "start_ns": started,
                "end_ns": ended, "wall_ns": ended - started, "complete": complete})

    def object_bytes(self, key):
        runner.digest(key, "original cost object")
        refs = [ref for path, ref in self._refs.items()
                if Path(path).parent.name == "objects" and Path(path).name == key == ref["sha256"]]
        require(bool(refs), "original cost object was not captured")
        return self.ref_bytes(refs[0])

    def snapshot_bytes(self, reference):
        require(not self._broken and type(reference) is dict, "original nonterminal snapshot reference required")
        selected = self._snapshots.get((reference.get("path"), reference.get("sha256")))
        require(selected is not None and same(selected[0], reference), "snapshot was not physically captured")
        require(time.monotonic_ns() < self._observer["deadline_ns"], "read-only cost observer expired")
        started = time.monotonic_ns()
        raw = selected[1]
        ended = time.monotonic_ns()
        self._measurements.append({"operation": "read_captured_nonterminal_snapshot", "start_ns": started,
            "end_ns": ended, "wall_ns": ended - started, "complete": True,
            "establishes_process_eof_or_settled_cost": False})
        return raw


def read_task_costs(plan_path, expected_plan_sha256, task_id, *, admission, support, observer_interval):
    """Retain each original arm independently, without opening private inputs."""
    started = time.monotonic_ns()
    observer = observation_interval(observer_interval)
    require(type(admission) is parent_reader.ParentAdmission and type(support) is support_reader.SupportedPackage
        and admission._deadline_ns == observer["deadline_ns"], "actual same-interval cost parent/support readers required")
    rb = submissions.Readback(observer["deadline_ns"])
    raw, plan_reference = rb.observed(runner.physical_path(str(plan_path), "original cost plan"))
    plan = runner.validate_plan(raw, expected_plan_sha256)
    study = runner.Study(plan["study"])
    for module, name in ((sys.modules[__name__], SELF), (runner, runner.SELF), (submissions, submissions.SELF),
        (producer, producer.SELF),
        (producer.judge, "tools/hia_maintenance_judge.py"),
        (provider, "tools/hia_maintenance_provider.py"), (mcp, "tools/hia_maintenance_mcp.py"),
        (parent_reader, "tools/hia_maintenance_parent.py"), (support_reader, "tools/hia_maintenance_support.py")):
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                "cost reader must execute only the exact frozen complete study source")
        runner.source_bytes(study.root, name, study.files[name])
    runner.protocol_admission(study, plan, parent_reader)
    rb.verify_file(plan["provider"]["binary"])
    require(all(same(admission._request.get(key), plan["parent"][key]) for key in
        ("runtime_source", "hepta_source", "campaign", "outer_sha256")), "cost reader selected another parent pair")
    parent_binding, support_binding = admission.check_parent(), support.check_files()
    require(sha256(runner.encoded(parent_binding)).hexdigest() == plan["parent"]["binding_sha256"]
        and runner.encoded(support_binding) == rb.read(plan["support"]["manifest"])
        and sha256(runner.encoded(support_binding)).hexdigest() == plan["support"]["binding_sha256"]
        and support.package_root == Path(plan["support"]["output"]) / "package"
        and support_binding.get("parent_binding_sha256") == plan["parent"]["binding_sha256"],
        "cost parent/support full physical binding differs")
    combined = runner.CombinedAdmission(admission, support, plan["study"])
    public, rows = submissions._public_rows(plan, task_id, rb)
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
        require(admission._deadline_ns == observer["deadline_ns"] and runner.boot_id() == observer["boot_id"],
                "read-only cost clock was replaced")
        study.check()
        require(same(admission.check_parent(), parent_binding) and same(support.check_files(), support_binding),
                "original cost parent/support changed")
        current = producer.timing_environment(public)
        require(all(current[key] == environment[key] for key in ("host_sha256", "boot_sha256")),
                "read-only cost host or boot changed")
        rb.before()

    recheck()
    for selected in readbacks: selected.terminal()
    binding = {"schema": "hepta.hia.maintenance-task-cost-readback.v3", "plan": plan_reference,
        "task_id": task_id, "phase": rows[runner.ARMS[0]]["phase"], "study": deepcopy(plan["study"]), "clock": clock,
        "parent_binding_sha256": plan["parent"]["binding_sha256"], "support_binding_sha256": plan["support"]["binding_sha256"],
        "provider": deepcopy(plan["provider"]), "public_task": rows[runner.ARMS[0]]["public"],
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
            "shared_preparation": preparation, "all_original_arms_closed": all(row["closed"] for row in arms.values())}},
        readbacks=readbacks, recheck=recheck, observer=observer, snapshots=snapshots,
        measurements=[{"operation": "independent_original_task_cost_readback", "start_ns": started,
                       "end_ns": ended, "wall_ns": ended - started, "complete": True}])
