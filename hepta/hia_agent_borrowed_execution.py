"""Explicit proof-and-load execution of returning v9 borrowed word calls.

Only the operator can install this mode. Candidate and baseline are the same
frozen Core. Every call starts with private disjoint snapshots. The separate
model still checks arbitrary ABI words, including overlapping ranges.
"""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import mmap
import os
from pathlib import Path
import time

from .hia_agent_buffers import buffer_bytes, buffer_observation, validate_cases
from .hia_agent_scalar_call_execution import PHASES, SUBJECT_KEYS, _remaining, query_names, source_identity
from .hia_agent_store import digest, reject
from .hia_scalar_call_execution_scope import (BORROWED_RANGES, BORROWED_PROFILES,
    checked_encoding_identity, require_reference_selection)
from .hia_safe_core import (ARTIFACT_PROFILE_V3, MULTI_WORD_LAYOUT, MULTI_WORD_ARTIFACT_PROFILE,
    LOANS, WORD_MEMORY, _profile)

MODE = "borrowed-word-loaded-execution"
FIELD = "borrowed_word_execution_profile"
SUBJECT_KIND = "borrowed-word-execution-subject"
SUBJECT_SCHEMA = "hepta.hia.agent.borrowed-word-execution-subject.v1"
INPUT_SCHEMA = "hepta.hia.agent.borrowed-word-execution-inputs.v1"
REPORT_SCHEMA = "hepta.hia.agent." + MODE + "-observation.v1"


def require(value, message):
    if not value:
        reject("E_HIA_EXECUTION_BINDING", message, "execution")


def validation_name(profile):
    require(profile in BORROWED_PROFILES, "unknown borrowed execution profile")
    return "validation_borrowed_ranges" if profile == BORROWED_RANGES else "validation_borrowed_word"


def configure(bodies, profile):
    from .hia_safe_core import OPERATIONS_V3
    chosen = validation_name(profile)
    for name in ("validation_scalar_calls", "validation_borrowed_word", "validation_borrowed_ranges"):
        if name != chosen:
            del bodies[name]
    bodies["validation"]["changed_Core_acceptance"] = {"supported": False,
        "identical_frozen_core_required": True, "behavior_equivalence_required": True}
    ranges = 2 if profile == BORROWED_RANGES else 1
    limits = dict(bodies[chosen]["limits"], borrowed_ranges=ranges)
    bodies["backend"]["borrowed_byte_snapshots"].update(
        independent_native_refinement=chosen,
        observation="all external bytes on normal return, fresh initial bytes on every repetition")
    bodies["target"].update(abi="SysV AMD64 borrowed snapshots, u64/usize scalar arguments, packed full RAX")
    bodies["plan"].update(supported_schemas=[], choices="canonical borrowed output only")
    bodies["backend"].update(execution_profile=profile, machine_encoding=checked_encoding_identity(),
        output_kinds=["shared"], codegen_kinds=["canonical"], core_schemas=["hepta.hia.program.v9"],
        max_exports=1, execution_borrowed_ranges=ranges,
        checked_release_required=True, identical_frozen_core_required=True, returning_workloads_only=True,
        opcodes=sorted(OPERATIONS_V3), limits=limits, max_stack_frame_bytes=limits["stack_bytes"],
        external_abi="one exact v2 export, u64/usize scalars, one or two owned byte snapshots, packed u32 result",
        execution_scope="fresh model validation before loading and fresh proof plus complete RX observations before and after calls",
        retained_receipt_authorizes_execution=False, full_rax_observed=True)


def discovery_examples(profile):
    pair = profile == BORROWED_RANGES
    params = ([{"name": "source", "type": "readbuf"}] if pair else []) + [{"name": "target", "type": "mutbuf"}]
    def op(name, args, out=None, **attrs):
        return {"op": name, "args": args, "out": [] if out is None else [{"name": out[0], "type": out[1]}],
                "attrs": attrs}
    ops = [op("const", [], ("offset", "usize"), value=0),
           (op("buffer.load.u64.be", ["source", "offset"], ("value", "u64")) if pair else
            op("const", [], ("value", "u64"), value=17)),
           op("buffer.store.u64.be", ["target", "offset", "value"]),
           op("const", [], ("done", "u32"), value=0)]
    fn = {"name": "write_word", "params": params, "returns": ["u32"],
          "effects": (["read"] if pair else []) + ["write", "trap"], "entry": "entry",
          "blocks": [{"id": "entry", "params": params, "ops": ops, "term": {"op": "ret", "values": ["done"]}}]}
    args = ([{"bytes_hex": "0102030405060708"}] if pair else []) + [{"byte_length": 8, "fill_byte": 0}]
    return {"schema": "hepta.hia.agent.examples.v1", "candidate_import_format": "core-json",
        "core": {"schema": "hepta.hia.program.v9", "module": "borrowed", "functions": [fn]},
        "execution_profile": profile,
        "workload": {"schema": "hepta.hia.agent.workload.v2",
            "foreign_buffer_exports": [{"function": fn["name"], "max_buffer_bytes": 32}],
            "cases": [{"function": fn["name"], "arguments": args, "expected": {"status": "returned", "values": [0]}}],
            "warmup_iterations": 0, "repetitions": 1},
        "cost_policy": {"schema": "hepta.hia.agent.cost-policy.v1",
            "external_costs": {"model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
            "external_costs_complete": False, "expected_invocations": "0"}}


def admit_program(program, profile, exports):
    from .hia_program import verify_program
    checked = verify_program(program)
    multi = profile == BORROWED_RANGES
    require(profile in BORROWED_PROFILES and len(exports) == 1, "exact frozen export required")
    from .hia_safe_core import SafeCoreRejected
    try:
        fn, blocks = _profile(checked, foreign_buffer_exports=exports, profile_version=3, multi_word=multi)
    except SafeCoreRejected as error:
        reject("E_HIA_EXECUTION_PROFILE", str(error), "execution")
    types = [p["type"] for p in fn["params"]]
    if (sum(t in LOANS for t in types) != (2 if multi else 1)
            or not all(t in LOANS or t in ("u64", "usize") for t in types)
            or not any(op["op"] in WORD_MEMORY for block in blocks.values() for op in block["ops"])):
        reject("E_HIA_EXECUTION_PROFILE",
               "borrowed execution needs the selected ranges, word operations and full-width scalar arguments",
               "execution")
    return checked


def case_digest(cases):
    # The evaluator adds complete VM expectations to the native requests.
    # The function and the exact external arguments must survive that projection.
    return digest([{"function": c["function"], "arguments": c["arguments"]} for c in cases])


def admit_inputs(inputs, final_bytes, signatures):
    require_reference_selection()
    require(type(inputs) is dict and set(inputs) == {"schema", "execution_profile", "subject_ref",
        "subject", "core", "object_bytes_hex", "source_identity"} and inputs["schema"] == INPUT_SCHEMA,
        "unknown borrowed execution input")
    profile, subject, ref = inputs["execution_profile"], inputs["subject"], inputs["subject_ref"]
    require(profile in BORROWED_PROFILES and type(subject) is dict and set(subject) == SUBJECT_KEYS
            and subject["schema"] == SUBJECT_SCHEMA and subject["execution_profile"] == profile
            and type(ref) is dict and set(ref) == {"id", "sha256", "uri"} and ref["sha256"] == digest(subject),
            "borrowed execution selection or retained input changed")
    exports = tuple(map(tuple, subject["foreign_buffer_exports"]))
    program = admit_program(inputs["core"], profile, exports)
    from .hia_agent_service import _signatures
    require(type(inputs["object_bytes_hex"]) is str and len(inputs["object_bytes_hex"]) <= 2 * 1024 * 1024,
            "borrowed object exceeds the execution budget")
    obj = bytes.fromhex(inputs["object_bytes_hex"])
    identity = source_identity()
    require(inputs["source_identity"] == identity and type(subject["installation"]) is dict
            and all(subject["installation"].get(k) == identity[k] for k in ("worker_sha256", "catalog_sha256")),
            "borrowed execution worker or checker changed")
    native = subject["native_build"]
    require(obj.hex() == inputs["object_bytes_hex"] and type(native) is dict
            and program.sha256 == subject["core_sha256"] == native.get("core_sha256")
            and program.input_sha256 == subject["input_sha256"] == native.get("input_sha256")
            and sha256(obj).hexdigest() == subject["object_sha256"] == native.get("object_sha256")
            and subject["object_artifact"] == native.get("object_artifact")
            and subject["object_artifact"]["sha256"] == subject["object_sha256"]
            and sha256(final_bytes).hexdigest() == subject["final_image_sha256"] == native.get("artifact_sha256")
            and digest(subject["signatures"]) == digest(signatures) == digest(_signatures(program, exports))
            and native.get("foreign_buffer_exports") == subject["foreign_buffer_exports"]
            and subject["output_kind"] == native.get("kind") == "shared"
            and subject["codegen"].get("kind") == "canonical" and subject["machine_plan"] is None
            and native.get("machine_plan_sha256") is None,
            "borrowed execution input differs from the frozen Core, object, ELF or signature")
    return program, obj


def check_validation(report, inputs, program, obj, final):
    import z3
    from .hia_safe_core import (ARTIFACT_OBLIGATIONS, ARTIFACT_PROPERTY, ASSUMPTIONS, CLAIMS,
        LIMITS, MULTI_WORD_ASSUMPTIONS, MULTI_WORD_CLAIMS, MULTI_WORD_LIMITS, SCHEMA,
        UNPROVED_OBLIGATIONS, WORD_MEMORY_CLAIMS, _checker_source_identity, _solver_identity)
    from .hia_safe_core_elf import bind_final_artifact
    multi = inputs["execution_profile"] == BORROWED_RANGES
    profile = MULTI_WORD_ARTIFACT_PROFILE if multi else ARTIFACT_PROFILE_V3
    exports = inputs["subject"]["foreign_buffer_exports"]
    entry = exports[0][0]
    raw = {"core_sha256": program.sha256, "input_sha256": program.input_sha256,
        "object_sha256": sha256(obj).hexdigest(), "final_image_sha256": sha256(final).hexdigest(),
        "entry_symbol": entry, "foreign_buffer_exports": exports}
    if multi:
        raw["artifact_layout"] = MULTI_WORD_LAYOUT
    identity, solver = _checker_source_identity(), _solver_identity(z3)
    expected = {"schema": SCHEMA, "profile": profile, "artifact_input_profile": profile,
        "validation_mode": "independent_supplied_bytes", "subject": raw, "property": ARTIFACT_PROPERTY,
        "core_sha256": program.sha256, "input_sha256": program.input_sha256, "core_schema": "hepta.hia.program.v9",
        "function": entry, "foreign_buffer_exports": exports, "backend_implementation_sha256": None,
        "source_identity": identity, "solver": solver,
        "checker": {"name": "hepta.hia_safe_core.validate_safe_core_artifact", "source_identity": identity,
                    "solver": solver, "producer_reemission_used": False},
        "assumptions": MULTI_WORD_ASSUMPTIONS if multi else ASSUMPTIONS,
        "limits": MULTI_WORD_LIMITS if multi else LIMITS, "unproved_obligations": UNPROVED_OBLIGATIONS,
        "ok": True, "complete": True, "status": "smt_validated",
        "claims": {**CLAIMS, **(MULTI_WORD_CLAIMS if multi else WORD_MEMORY_CLAIMS)},
        "image_binding": bind_final_artifact(obj, final, entry)["binding"]}
    require(type(report) is dict and digest({k: report[k] for k in expected if k in report}) == digest(expected),
            "borrowed proof identity, artifact or conclusion differs")
    rows = report.get("obligations")
    require(type(rows) is list and len(rows) == len(ARTIFACT_OBLIGATIONS)
            and all(type(r) is dict and r.get("name") == name and r.get("result") == r.get("expected") == answer
                    and r.get("query_file") == f"{i:02d}-{name}.smt2" and type(r.get("query_sha256")) is str
                    and len(r["query_sha256"]) == 64 for i, (r, (name, answer)) in enumerate(zip(rows, ARTIFACT_OBLIGATIONS))),
            "borrowed proof lacks all five ordered model queries")


def _invoke(function, types, case, files, expected, warmup, repetitions, deadline):
    """The child maps only the snapshots prepared for this case by its owner."""
    records = {row["argument"]: row for row in files}
    require(len(records) == len(files) == sum(t in LOANS for t in types), "snapshot inventory differs")
    with ExitStack() as custody:
        mappings, args, identities = [], [], set()
        for i, (typ, value) in enumerate(zip(types, case["arguments"])):
            if typ not in LOANS:
                args.append(value)
                continue
            row, initial = records[i], buffer_bytes(value)
            require(row["kind"] == typ and row["byte_length"] == len(initial), "borrowed snapshot shape changed")
            fd = os.open(row["path"], os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
            try:
                info = os.fstat(fd)
                require(info.st_size == max(1, len(initial)) and (info.st_dev, info.st_ino) not in identities,
                        "borrowed ranges need distinct exact backing files")
                identities.add((info.st_dev, info.st_ino))
                memory = custody.enter_context(mmap.mmap(fd, info.st_size, flags=mmap.MAP_SHARED,
                    prot=mmap.PROT_READ | mmap.PROT_WRITE))
            finally:
                os.close(fd)
            args.extend((ctypes.addressof(ctypes.c_ubyte.from_buffer(memory)), len(initial)))
            mappings.append((i, typ, initial, memory))
        elapsed, probe = 0, None
        for iteration in range(warmup + repetitions + 1):
            require(_remaining(deadline) > 0, "borrowed native deadline expired")
            for i, typ, initial, memory in mappings:
                memory[:len(initial)] = initial
            start = time.perf_counter_ns()
            full = int(function(*args))
            duration = time.perf_counter_ns() - start
            buffers = [buffer_observation(i, typ, memory[:len(initial)]) for i, typ, initial, memory in mappings]
            require(full < 1 << 32 and expected["values"] == [full] and expected["buffers"] == buffers,
                    "full RAX, ABI status or final caller bytes differ from the VM")
            if iteration == 0:
                probe = full
            if iteration > warmup:
                elapsed += duration
        return {"status": "returned", "values": [full], "buffers": buffers, "elapsed_ns": str(elapsed),
                "mismatch": False, "full_rax": str(full), "abi_probe_rax": str(probe)}


def execute(request, final_bytes, *, memory_fd):
    from .hia_agent_runner import _sealed_native_functions
    from .hia_agent_service import _vm_observation
    from .hia_safe_core import validate_safe_core_artifact
    from .hia_safe_core_loaded import bind_loaded_safe_core_artifact, _loaded_checker_source_identity
    require(type(memory_fd) is int and memory_fd >= 0 and ctypes.CDLL(None).prctl(3, 0, 0, 0, 0) == 0,
            "borrowed execution requires its own nondumpable child")
    inputs = request["execution_inputs"]
    program, obj = admit_inputs(inputs, final_bytes, request["signatures"])
    deadline = int(request["execution_deadline_ns"])
    cases, files = request["cases"], request["snapshot_files"]
    warmup, repetitions = request["warmup"], request["repetitions"]
    validate_cases(request["signatures"], cases)
    exports = tuple(map(tuple, inputs["subject"]["foreign_buffer_exports"]))
    require(request["foreign_buffer_exports"] == inputs["subject"]["foreign_buffer_exports"]
            and cases and len(files) == len(cases) and type(warmup) is int and 0 <= warmup <= 1000000
            and type(repetitions) is int and 1 <= repetitions <= 1000000, "borrowed workload binding differs")
    # In particular a future lease can supply a shorter range than the
    # original workload. Reject an expected trap before mapping any candidate.
    expected = [_vm_observation(program, case, foreign_buffer_exports=exports) for case in cases]
    require(all(row["status"] == "returned" for row in expected), "borrowed release requires returning cases")
    root = Path(request["execution_query_directory"])
    root.mkdir(parents=False, exist_ok=False)
    entry = exports[0][0]
    def prove(phase):
        remaining = min(15000, _remaining(deadline))
        require(remaining >= 100, "no borrowed proof budget remains")
        report = validate_safe_core_artifact(program, obj, final_bytes, profile_version=3,
            artifact_layout=MULTI_WORD_LAYOUT if inputs["execution_profile"] == BORROWED_RANGES else None,
            foreign_buffer_exports=exports, timeout_ms=remaining, query_directory=root / phase)
        check_validation(report, inputs, program, obj, final_bytes)
        require(source_identity() == inputs["source_identity"] and _remaining(deadline) > 0,
                "borrowed execution identity or deadline changed")
        return report
    preload = prove("preload")
    with _sealed_native_functions(final_bytes, request["signatures"], include_descriptor=True) as (fd, functions):
        function = functions[entry]
        def observe(phase):
            proof = prove(phase)
            binding = bind_loaded_safe_core_artifact(obj, final_bytes, entry, fd, function, memory_fd=memory_fd)
            require(binding["image_binding"] == proof["image_binding"] and _remaining(deadline) > 0,
                    "live mapping differs from the exact borrowed proof")
            return {"semantic_validation": proof, "loaded_binding": binding,
                    "loaded_checker_source_identity": _loaded_checker_source_identity()}
        before = observe("before")
        observations = [_invoke(function, request["signatures"][entry]["params"], case, snapshots, vm,
                                warmup, repetitions, deadline) for case, snapshots, vm in zip(cases, files, expected)]
        after = observe("after")
        require(before["loaded_binding"] == after["loaded_binding"], "borrowed RX bytes or mapping changed")
        del function
    require(source_identity() == inputs["source_identity"] and ctypes.CDLL(None).prctl(3, 0, 0, 0, 0) == 0
            and _remaining(deadline) > 0, "borrowed cleanup, identity or deadline changed")
    return {"schema": REPORT_SCHEMA, "artifact_sha256": sha256(final_bytes).hexdigest(), "worker_pid": os.getpid(),
        "case_sha256": case_digest(cases), "memory_observation": "read-only-current-process-descriptor",
        FIELD: inputs["execution_profile"], "execution_subject": inputs["subject_ref"],
        "source_identity": inputs["source_identity"], "planned_cases": len(cases), "completed_cases": len(cases),
        "warmup": warmup, "repetitions": repetitions, "measured_calls": len(cases) * repetitions,
        "observations": observations, "total_native_ns": str(sum(int(row["elapsed_ns"]) for row in observations)),
        "abi_probe_calls": len(cases), "complete": True, "full_rax_observed": True, "core_dump_disabled": True,
        "fresh_execution_process": True, "successor_process_reuse": False, "native_code_executed": True,
        "original_child_deadline_met": True, "fresh_supplied_byte_validation": True,
        "retained_receipt_authorizes_execution": False, "validation": preload, "loaded_before": before,
        "loaded_after": after, "timing_scope": "ctypes calls only inside original proof-and-load child wall budget"}


def check_report(report, inputs, object_bytes, final_bytes, program, cases, queries, *, deadline_met):
    from .hia_agent_leaf_execution import _observed_u64
    from .hia_safe_core_loaded import _loaded_checker_source_identity
    require(type(report) is dict and report.get("schema") == REPORT_SCHEMA and deadline_met is True
            and report.get("case_sha256") == case_digest(cases)
            and report.get("memory_observation") == "read-only-current-process-descriptor"
            and report.get("artifact_sha256") == sha256(final_bytes).hexdigest()
            and type(report.get("worker_pid")) is int and report["worker_pid"] > 0
            and report.get(FIELD) == inputs["execution_profile"] and report.get("execution_subject") == inputs["subject_ref"]
            and report.get("source_identity") == inputs["source_identity"] == source_identity()
            and all(report.get(k) is True for k in ("fresh_execution_process", "core_dump_disabled", "complete",
                "native_code_executed", "original_child_deadline_met", "fresh_supplied_byte_validation", "full_rax_observed"))
            and report.get("successor_process_reuse") is False and report.get("retained_receipt_authorizes_execution") is False,
            "borrowed execution process, selection or deadline differs")
    from .hia_safe_core_elf import _ELF
    rx, = [s for s in _ELF(final_bytes, 3).segments if s["type"] == 1 and s["flags"] & 1]
    source = final_bytes[rx["offset"]:rx["offset"] + rx["filesz"]]
    phases = [report["validation"]]
    image = phases[0]["image_binding"]
    entry_offset = image["linked_text_file_offset"] + image["entry_offset"]
    entry = inputs["subject"]["foreign_buffer_exports"][0][0]
    for key in ("loaded_before", "loaded_after"):
        observation = report[key]
        phases.append(observation["semantic_validation"])
        bound = observation["loaded_binding"]
        require(observation["loaded_checker_source_identity"] == _loaded_checker_source_identity()
                and bound["schema"] == "hepta.hia.safe-core-loaded-binding.v1"
                and bound["image_binding"] == image
                and bound["loaded_executable_bytes"] == len(source)
                and bound["loaded_executable_sha256"] == sha256(source).hexdigest()
                and bound["loaded_mapping"]["file_bytes"] == len(final_bytes)
                and bound["entry_file_offset"] == bound["loaded_mapping"]["symbols"][entry]["file_offset"] == entry_offset
                and bound["exact_sealed_file_bytes_observed"] is True and bound["exact_live_executable_bytes_observed"] is True
                and bound["serialized_evidence_is_authority"] is False, "borrowed loaded bytes were not observed")
        cursor = 0
        for segment in bound["executable_ranges"]:
            require(segment["permissions"] == "r-xp" and segment["start_offset"] == cursor
                    and segment["file_offset"] == rx["offset"] + cursor
                    and type(segment["bytes"]) is int and segment["bytes"] > 0,
                    "borrowed executable range is incomplete or maps different bytes")
            cursor += segment["bytes"]
        require(cursor == len(source), "borrowed loaded executable coverage differs")
    require(report["loaded_before"]["loaded_binding"] == report["loaded_after"]["loaded_binding"],
            "borrowed loaded evidence changed")
    for proof in phases:
        check_validation(proof, inputs, program, object_bytes, final_bytes)
    require([q["name"] for q in queries] == list(query_names()), "borrowed proof query inventory differs")
    for query, (phase, row) in zip(queries, ((phase, row) for phase, proof in zip(PHASES, phases)
                                          for row in proof["obligations"])):
        require(query["name"] == phase + "/" + row["query_file"]
                and sha256(query["data"]).hexdigest() == query["sha256"] == row["query_sha256"],
                "borrowed proof query content differs")
    rows = report.get("observations")
    require(type(rows) is list and len(rows) == len(cases) == report["planned_cases"] == report["completed_cases"]
            and report["abi_probe_calls"] == len(cases) and type(report["warmup"]) is int and 0 <= report["warmup"] <= 1000000
            and type(report["repetitions"]) is int and 1 <= report["repetitions"] <= 1000000
            and report["measured_calls"] == len(cases) * report["repetitions"], "borrowed workload inventory differs")
    elapsed = 0
    for row, case in zip(rows, cases):
        value = _observed_u64(row["full_rax"])
        require(row["status"] == "returned" and value < 1 << 32 and digest(row["values"]) == digest([value])
                and row["abi_probe_rax"] == row["full_rax"] and row["mismatch"] is False
                and type(row["buffers"]) is list and row["buffers"], "borrowed ABI output is incomplete")
        if "expected" in case:
            require(all(row[k] == v for k, v in case["expected"].items()), "borrowed result differs from the frozen workload")
        elapsed += _observed_u64(row["elapsed_ns"])
    require(_observed_u64(report["total_native_ns"]) == elapsed, "borrowed timing differs")
    return True


def check_snapshots(measurements, label, normal, cases):
    snapshots = normal.get("buffer_snapshots")
    rows = normal["report"]["observations"]
    reference = measurements["reference_runs"][label]
    require(reference["status"] == "returned" and reference["termination_confirmed"] is True
            and reference["report"]["complete"] is True, "retained borrowed VM run is incomplete")
    refs = reference["report"]["observations"]
    require(len(cases) == len(rows) == len(refs) and type(snapshots) is list and len(snapshots) == len(rows),
            "retained borrowed snapshot inventory differs")
    for i, (snapshot, row, vm) in enumerate(zip(snapshots, rows, refs)):
        require(digest(snapshot) == digest({"case": i, "buffers": row["buffers"]})
                and all(digest(row[k]) == digest(vm[k]) for k in ("status", "values", "buffers")),
                "borrowed observation differs from original VM or post-exit snapshots")
