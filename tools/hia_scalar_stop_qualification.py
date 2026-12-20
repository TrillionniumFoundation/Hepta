"""Original-evidence admission for one independently registered stopping consumer.

This closes a negative qualification boundary. It is not an NDU ranker, an
economic assessor, a benchmark rerun, or authority to adopt a candidate.
"""
from __future__ import annotations

from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

from tools import qualify_hia_scalar_abi_reuse_timing as historical

common = historical.common
SCHEMA = "hepta.hia.scalar-stop-qualification.v1"
HISTORY_SHA256 = "d617f14680d82d14f9f5ee72da24ae5dd24c18c08397164f8cbd7aa7d5f7b1be"
HISTORY_BYTES = 1279481
REGISTRATION_SHA256 = "793449492ec194b50dedf99f7398bb44323ca14175efdde5ab0b437a815e24fa"
RESULT_SHA256 = "52aac3bc451a3ef22c8e8227028fbaf69883aa8bff673bbc63b4d7a2f09c43f3"
PREFIX = "timing-r1/"
INCUMBENT = "hia_leaf_v2"
CANDIDATE = "hia_leaf_v3"
SHA = re.compile(r"[0-9a-f]{64}\Z")
HORIZON_FIELDS = ("future_use_horizon", "complete_agent_costs",
                  "independent_task_judge", "provider_cost_receipts")


class EvidenceRejected(ValueError):
    pass


def require(value, reason):
    if not value:
        raise EvidenceRejected(reason)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(raw):
    return sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    def nonfinite(_value):
        raise EvidenceRejected("nonfinite JSON number")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def read_regular(path, maximum=8 * 1024 * 1024):
    """Capture one bounded regular file without following its final symlink."""
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= maximum, "unbounded or nonregular input")
        chunks, total = [], 0
        while True:
            raw = os.read(descriptor, min(65536, maximum + 1 - total))
            if not raw:
                break
            chunks.append(raw)
            total += len(raw)
            require(total <= maximum, "input exceeds its byte bound")
        after = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        require(tuple(getattr(before, key) for key in fields) ==
                tuple(getattr(after, key) for key in fields) and total == before.st_size,
                "input changed during capture")
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def archive_members(raw):
    require(type(raw) is bytes and len(raw) == HISTORY_BYTES
            and digest(raw) == HISTORY_SHA256, "different original experiment archive")
    result = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(len(infos) == 892 and sum(row.file_size for row in infos) <= 8 * 1024 * 1024,
                "historical archive inventory or expansion differs")
        for info in infos:
            name, path = info.filename, PurePosixPath(info.filename)
            require(name not in result and not path.is_absolute()
                    and path.as_posix() == name and "\\" not in name
                    and "\0" not in name and ".." not in path.parts
                    and not info.is_dir()
                    and stat.S_IFMT(info.external_attr >> 16) in {0, stat.S_IFREG}
                    and info.file_size <= 2 * 1024 * 1024,
                    "historical archive has duplicate, escaping or nonregular members")
            value = archive.read(info)
            require(len(value) == info.file_size, "historical member length differs")
            result[name] = value
    return result


def _member(members, name):
    require(name in members and type(members[name]) is bytes, "missing original member: " + name)
    return members[name]


def _json(members, name):
    return strict_json(_member(members, name))


def _uint(value, reason, *, positive=False):
    require(type(value) is int and (0 < value if positive else 0 <= value)
            and value < 1 << 64, reason)
    return value


def _proof(members, name, build, registration, final_bytes, object_bytes, core):
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    checked = verify_program(core)
    proof_path = PREFIX + "child/" + name + ".proof.json"
    raw = _member(members, proof_path)
    proof = strict_json(raw)
    profile = ("hia.safe-core.pure-u8-scalar-leaf.immediate-alu.supplied-elf.x86_64.v1"
               if name == INCUMBENT else
               "hia.safe-core.pure-u8-scalar-leaf.abi-reuse.supplied-elf.x86_64.v1")
    subject = {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
        "object_sha256": digest(object_bytes), "final_image_sha256": digest(final_bytes),
        "entry_symbol": "affine", "foreign_buffer_exports": [],
        **build["proof_options"]}
    require(proof["schema"] == "hepta.hia.safe-core-machine-validation.v1"
            and proof["profile"] == proof["artifact_input_profile"] == profile
            and proof["subject"] == subject and proof["ok"] is True
            and proof["complete"] is True and proof["status"] == "smt_validated"
            and proof["validation_mode"] == "independent_supplied_bytes"
            and proof["core_sha256"] == build["core_sha256"] == checked.sha256
            and proof["input_sha256"] == checked.input_sha256
            and proof["backend_implementation_sha256"] is None,
            "original proof subject, policy or completion differs")
    require(type(proof["source_identity"]) is dict and proof["source_identity"]
            and all(registration["source_identity"].get(key) == value
                    for key, value in proof["source_identity"].items()),
            "original proof checker sources differ from registered source")
    solver = proof["solver"]
    require(type(solver) is dict and solver["name"] == "Z3" and solver["version"] == "4.15.4"
            and all(type(solver.get(key)) is str and SHA.fullmatch(solver[key])
                    for key in ("binding_sha256", "library_sha256"))
            and proof["checker"] == {"name": "hepta.hia_safe_core.validate_safe_core_artifact",
                "source_identity": proof["source_identity"], "solver": solver,
                "producer_reemission_used": False}, "original checker/solver identity differs")
    binding = bind_scalar_leaf_artifact(object_bytes, final_bytes, "affine")["binding"]
    require(proof["image_binding"] == binding, "original proof differs from actual object/final ELF")
    obligations = proof["obligations"]
    require(type(obligations) is list and len(obligations) == len(ARTIFACT_OBLIGATIONS),
            "incomplete original proof obligations")
    expected_files = set()
    for index, (row, (label, expected)) in enumerate(zip(obligations, ARTIFACT_OBLIGATIONS)):
        query_name = f"{index:02d}-{label}.smt2"
        query_path = PREFIX + "child/" + name + ".queries/" + query_name
        require(row["name"] == label and row["expected"] == row["result"] == expected
                and row["query_file"] == query_name
                and row["query_sha256"] == digest(_member(members, query_path))
                and _json(members, query_path + ".result.json") == row,
                "original proof query bytes or solver result differ")
        expected_files.update((query_path, query_path + ".result.json"))
    require({path for path in members if path.startswith(PREFIX + "child/" + name + ".queries/")}
            == expected_files, "original proof query inventory differs")
    return proof, binding, digest(raw)


def validate_members(members):
    """Check every original sample and its transitive retained byte bindings.

    Receipt consistency is not authentication of an external provider or clock.
    A successful replay never substitutes these old proofs for a fresh proof.
    """
    configuration = historical.protocol()
    registration_raw = _member(members, PREFIX + "REGISTRATION.json")
    result_raw = _member(members, PREFIX + "RESULT.json")
    require(digest(registration_raw) == REGISTRATION_SHA256
            and digest(result_raw) == RESULT_SHA256, "historical registration/result identity differs")
    registration, result = strict_json(registration_raw), strict_json(result_raw)
    plan = _json(members, PREFIX + "PLAN.json")
    schedule = common.schedule(configuration)
    require(plan == {"protocol": configuration, "schedule": schedule}
            and registration["protocol"] == result["protocol"] == configuration
            and registration["schedule"] == schedule and len(schedule) == 124
            and registration["schema"] == historical.SCHEMA + ".registration"
            and result["schema"] == historical.SCHEMA,
            "historical frozen protocol or complete schedule differs")
    require(registration["implementation"] == historical.implementation_identity(),
            "historical runner or protocol source differs")
    for path in ("tools/qualify_hia_scalar_abi_timing.py",
                 "tools/qualify_hia_scalar_abi_reuse_timing.py",
                 "benchmarks/hia_scalar_abi_timing/PROTOCOL.json",
                 "benchmarks/hia_scalar_abi_timing/driver.c",
                 "benchmarks/hia_scalar_abi_reuse/PROTOCOL.json",
                 "benchmarks/hia_scalar_abi_reuse/driver.c"):
        require(_member(members, "source-delta/" + path) == read_regular(historical.ROOT / path),
                "retained historical source bytes differ")
    require(digest(_member(members, PREFIX + "driver.c")) == registration["driver_source_sha256"]
            and digest(_member(members, PREFIX + "loop.so")) == registration["loop_sha256"],
            "shared C loop or source identity differs")
    child = _json(members, PREFIX + "child/CHILD.json")
    require(result["status"] == "completed" and result["errors"] == []
            and result["functional_acceptance"] is True and result["planned_samples"] == 124
            and result["measurement_child_requested"] is True
            and result["native_timing_return_observed"] is True
            and result["child"] == child and child["status"] == "completed"
            and child["source_inputs_unchanged"] is True
            and child["schema"] == historical.SCHEMA + ".child"
            and child["registration_sha256"] == result["registration_sha256"] == REGISTRATION_SHA256
            and child["selected_cpu"] == registration["selected_cpu"]
            and child["loop_binding"] == child["final_loop_binding"],
            "original measurement child is not complete and bound")
    _uint(child["process_id"], "invalid original process identity", positive=True)
    loop_binding = child["loop_binding"]
    require(loop_binding["seals"] & 15 == 15
            and loop_binding["file_bytes"] == len(_member(members, PREFIX + "loop.so"))
            and loop_binding["serialized_evidence_is_authority"] is False
            and loop_binding["symbols"]["hia_time_u8"]["permissions"] == "r-xp",
            "original C loop mapping receipt differs")
    command = _json(members, PREFIX + "commands/measurement-child.command.json")
    require(command["status"] == "completed" and command["returncode"] == 0 and command["stderr"] == ""
            and strict_json(command["stdout"])["status"] == "completed"
            and command["argv"][1:3] == ["-B", registration["source_root"] +
                "/tools/qualify_hia_scalar_abi_reuse_timing.py"]
            and command["argv"][3:6] == ["measure-child", "--source-root", registration["source_root"]],
            "original owned measurement command did not complete")
    require(result["builds"] == result["build_attempts"] == registration["builds"]
            and [(row["arm"], row["kind"]) for row in result["builds"]] == list(historical.ARM_KINDS.items()),
            "historical build attempts were omitted or changed")
    builds = {row["arm"]: row for row in result["builds"]}
    preparations, bindings, proofs = {}, {}, {}
    for name, build in builds.items():
        require(build["status"] == "built" and _json(members, PREFIX + "arms/" + name + "/BUILD.json") == build,
                "original build receipt differs")
        final_bytes = _member(members, PREFIX + "arms/" + name + "/final.so")
        require(digest(final_bytes) == build["artifact_sha256"], "historical final image bytes differ")
        prepared_path = PREFIX + "child/" + name + ".preparation.json"
        prepared = _json(members, prepared_path)
        preparations[name] = prepared
        require(prepared["arm"] == name and prepared["status"] == "prepared"
                and prepared["before_correctness"] == prepared["after_correctness"],
                "historical preparation or correctness mapping differs")
        _uint(prepared["function_address"], "invalid original function pointer", positive=True)
        if build["kind"].startswith("leaf"):
            object_bytes = _member(members, PREFIX + "arms/" + name + "/object.o")
            require(digest(object_bytes) == build["object_sha256"], "historical object bytes differ")
            proof, binding, proof_sha = _proof(members, name, build, registration, final_bytes, object_bytes,
                _json(members, PREFIX + "arms/" + name + "/core.json"))
            require(prepared["fresh_proof_requested"] is True and prepared["fresh_proof_validated"] is True
                    and prepared["proof_sha256"] == proof_sha and prepared["correctness_cases"] == 1024,
                    "historical leaf lacks complete fresh full-RAX preparation")
            bound = prepared["before_correctness"]
            require(bound["image_binding"] == binding
                    and bound["exact_sealed_file_bytes_observed"] is True
                    and bound["exact_live_executable_bytes_observed"] is True
                    and bound["serialized_evidence_is_authority"] is False
                    and bound["loaded_executable_bytes"] == build["machine_text_bytes"]
                    and bound["loaded_executable_sha256"] == binding["linked_text_sha256"]
                    and bound["loaded_mapping"]["file_bytes"] == len(final_bytes)
                    and bound["loaded_mapping"]["seals"] & 15 == 15,
                    "historical full live-image binding differs")
            text_offset = binding["linked_text_file_offset"]
            require(digest(final_bytes[text_offset:text_offset + bound["loaded_executable_bytes"]]) ==
                    bound["loaded_executable_sha256"], "historical observed executable bytes differ")
            proofs[name] = proof_sha
        else:
            bound = prepared["before_correctness"]
            require(prepared["correctness_cases"] == 256
                    and prepared["fresh_proof_requested"] is False
                    and prepared["fresh_proof_validated"] is False
                    and bound["artifact_sha256"] == digest(final_bytes)
                    and bound["scope"] == "sealed_file_and_entry_mapping_only"
                    and bound["semantic_proof_performed"] is False
                    and bound["complete_live_segment_observed"] is False
                    and bound["mapping"]["seals"] & 15 == 15
                    and bound["mapping"]["file_bytes"] == len(final_bytes)
                    and bound["mapping"]["symbols"]["affine"]["permissions"] == "r-xp",
                    "historical Rust/C++ u8 control binding differs")
        bindings[name] = prepared["before_correctness"]
    samples = []
    expected_sample_files = set()
    for planned in schedule:
        name = planned["arm"]
        path = PREFIX + f"child/sample-{planned['index']:04d}.json"
        expected_sample_files.add(path)
        row = _json(members, path)
        require(all(type(row.get(key)) is type(value) and row[key] == value for key, value in planned.items())
                and row["status"] == "observed" and row["timing_call_requested"] is True
                and row["timing_result_observed"] is True
                and row["process_id"] == child["process_id"]
                and row["registration_sha256"] == REGISTRATION_SHA256
                and row["entry_address"] == preparations[name]["function_address"]
                and row["pre_binding"] == row["post_binding"] == bindings[name],
                "historical sample lost its exact schedule, pointer or loaded binding")
        common.check_measurement(planned, row["entry_address"], row["measurement"])
        require(row["subject"] == {"artifact_sha256": builds[name]["artifact_sha256"],
            "object_sha256": builds[name].get("object_sha256"),
            "preparation_sha256": digest(_member(members, PREFIX + "child/" + name + ".preparation.json")),
            "fresh_proof_sha256": proofs.get(name)}, "historical sample proof/preparation subject differs")
        require(_uint(row["sample_wall_ns"], "invalid original sample cost", positive=True)
                >= row["measurement"]["elapsed_ns"], "nested timed cost exceeds sample wall")
        samples.append(row)
    require({name for name in members if name.startswith(PREFIX + "child/sample-")} == expected_sample_files
            and result["samples"] == samples, "historical sample denominator or terminal rows differ")
    summary = historical.summarize(samples, configuration)
    require(result["summary"] == summary and summary["complete"] is True
            and summary["observed_samples"] == 124
            and summary["reuse_vs_baseline"]["range_is_confidence_interval"] is False
            and result["performance_advantage_established"] is False
            and result["production_activation_allowed"] is False,
            "historical summary or qualification scope differs")
    total = _uint(result["total_observed_wall_ns"], "invalid historical outer wall", positive=True)
    require(sum(_uint(row["wall_ns"], "invalid historical build cost", positive=True)
                for row in result["build_attempts"]) <= total
            and sum(row["sample_wall_ns"] for row in samples) <= child["wall_ns"]
            and child["wall_ns"] <= command["wall_ns"] <= total
            and result["unmeasured_lifecycle_costs"] == configuration["unmeasured_lifecycle_costs"],
            "historical complete/nested cost inventory differs")
    return {"schema": SCHEMA + ".history", "status": "original_bytes_verified",
        "archive_sha256": HISTORY_SHA256, "registration_sha256": REGISTRATION_SHA256,
        "result_sha256": RESULT_SHA256, "samples_verified": 124, "rounds_verified": 31,
        "arm_order": list(historical.ARM_KINDS), "build_attempts_retained": len(result["build_attempts"]),
        "historical_outer_wall_ns": total,
        "historical_unmeasured_lifecycle_costs": result["unmeasured_lifecycle_costs"],
        "historical_cost_charged_to_current_run_ns": 0,
        "historical_cost_is_new_spend": False,
        "paired_v3_over_v2_median": summary["reuse_vs_baseline"]["median"],
        "latency_advantage_qualified": False,
        "observed_latency_improvement": summary["reuse_vs_baseline"]["median"] < 1,
        "range_is_confidence_interval": False,
        "incumbent": {key: builds[INCUMBENT][key] for key in
            ("arm", "kind", "artifact_sha256", "object_sha256", "core_sha256", "proof_options")},
        "candidate": {key: builds[CANDIDATE][key] for key in
            ("arm", "kind", "artifact_sha256", "object_sha256", "core_sha256", "proof_options")},
        "scope": "retained original byte/receipt consistency; external clock/provider provenance is not authenticated",
        "historical_receipt_authorizes_execution": False, "original_receipts_authenticated": False}


def qualify(history, economic_context=None):
    require(type(history) is dict and history.get("schema") == SCHEMA + ".history"
            and history.get("status") == "original_bytes_verified"
            and history.get("archive_sha256") == HISTORY_SHA256
            and history.get("samples_verified") == 124
            and history.get("latency_advantage_qualified") is False,
            "the closed stopping profile requires its validated historical evidence")
    context = ({key: None for key in HORIZON_FIELDS} if economic_context is None
               else economic_context)
    require(type(context) is dict and set(context) == set(HORIZON_FIELDS),
            "economic context fields must be explicit")
    require(context["future_use_horizon"] is None or type(context["future_use_horizon"]) is dict,
            "unknown future horizon cannot be supplied as zero")
    require(all(value is None or type(value) is dict for value in context.values()),
            "unobserved Agent costs/receipts cannot be replaced with zero")
    reasons = ["latency_advantage_not_qualified"]
    reasons += ["missing_" + key for key in HORIZON_FIELDS if context[key] is None]
    if any(value is not None for value in context.values()):
        reasons.append("supplied_economic_context_not_independently_authenticated")
    return {"schema": SCHEMA + ".decision", "status": "HOLD", "next_action": "stop",
        "selected_artifact": history["incumbent"]["artifact_sha256"],
        "rejected_candidate": history["candidate"]["artifact_sha256"],
        "reasons": reasons, "economic_context": context,
        "candidate_search_authorized": False, "candidate_adoption_authorized": False,
        "native_ndu_evaluated": False, "real_agent_economic_qualification": "HOLD",
        "economic_benefit_established": False, "performance_advantage_established": False,
        "original_macro_campaign_native_gate_modified": False}


def dispatch_stop(decision, owner):
    """Consume the decision before invoking the bounded incumbent owner."""
    require(type(decision) is dict and decision.get("schema") == SCHEMA + ".decision"
            and decision.get("status") == "HOLD" and decision.get("next_action") == "stop"
            and decision.get("candidate_search_authorized") is False
            and decision.get("candidate_adoption_authorized") is False
            and decision.get("native_ndu_evaluated") is False
            and decision.get("economic_benefit_established") is False,
            "this consumer cannot dispatch a candidate or an unqualified continuation")
    return owner.execute_incumbent(decision["selected_artifact"])
