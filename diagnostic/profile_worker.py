"""Fixed original-case VM diagnostic; never a complete qualification receipt."""
from __future__ import annotations
import argparse
import ast
import cProfile
import hashlib
import json
import os
from pathlib import Path
import pstats
import sys
import time
import traceback

HEAD = "93dc38752bc4300664d57aee58086a7c6d92fda8"
SLOT_INDEXES = (0, 1, 128, 512, 1024, 2048, 4096, 5193, 5194, 6000, 7000, 7573)
BOOT_INDEXES = (0, 1, 200, 231, 232, 1024, 4096, 8192, 12000, 13296, 13297, 15829)
COMPLETE_BOOT_PIN = {"bytes": 4764981, "sha256": "0e94dda78d7e70caf0b30a06fb685485d5a0c2b17f8e641a24ebfed9bb0dcd70"}
BASIS_OBSERVATIONS_PIN = {"bytes": 14164236, "sha256": "ab2caaa1efb077dd4b59fa7cba0c59567e026f2c5075820e732633f7dec27e17"}
BASE_INPUT_PIN = {"bytes": 31392, "sha256": "f7fd6d1057897a72ac4362ee76ba05fa10baac9628fa23e1a6cd21e6794eb074"}
SLOT_INPUT_PIN = {"bytes": 1706521, "sha256": "5f86f5c3f6af81694cbb24a597c27880b5cc5b27cfef5dcc647bdf6f4ee86cbf"}
CRITICAL = {"tests/hia_slot_operations_observer.py":{"bytes":20476,"sha256":"a5dede3ad7d516dac32042effbc515ff6c89296e036c88f80ac922283788d095"},"tests/hia_slot_public_observer_v4.py":{"bytes":10687,"sha256":"af55fcc86b0720e133293055f685c4675b5a417f962278bfce00b68f129b61b8"},"tests/hia_service_bootstrap_observer.py":{"bytes":42014,"sha256":"9ea37aa0509672dfd93c4d689633231299d1ee3158719c1d9a9d24caab3bd133"},"tests/hia_service_bootstrap_oracle.py":{"bytes":55695,"sha256":"5d71eb5bec45c4c735cdae479343431b3c4fbf5c155f336f06d179e0307ca140"},"tests/hia_service_bootstrap_support.py":{"bytes":29713,"sha256":"22ee44fe1c5200b45e482d6e0ea6e872f84c325cc4afe3278938e1b9396730be"},"tests/hia_independent_vm.py":{"bytes":331,"sha256":"f51700bc8bb36f3eaacc1fdb092c19d9db2d498342e8fbd4f73f6b5b416cb3cb"},"hepta/hia_program_runtime.py":{"bytes":52550,"sha256":"639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca"},"hepta/hia_program_runtime_prepared.py":{"bytes":8315,"sha256":"21a5d3f8dd32949448f0d3f05633e11b75abf849ed125414a858aa0f85fd8188"},"hepta/hia_program_runtime_dispatch.py":{"bytes":23556,"sha256":"e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264"}}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode()

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def save(path, value):
    raw = canonical(value) + b"\n"
    path = Path(path)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)

def selected(cases, indexes, count):
    if (type(cases) is not list or len(cases) != count
            or any(type(i) is not int or i < 0 or i >= count for i in indexes)
            or len(set(indexes)) != len(indexes)):
        raise ValueError("fixed full-domain selection differs")
    if len({case["id"] for case in cases}) != count:
        raise ValueError("full input has duplicate identities")
    return [cases[i] for i in indexes]

def verify_critical(root, read):
    for name, expected in CRITICAL.items():
        if pin(read(name, root=root)) != expected:
            raise ValueError("executing original source pin differs: " + name)

def closure(root):
    from tests import hia_service_bootstrap_support as support
    verify_critical(root, support._source_bytes)
    rows = support.source_snapshot()
    raw = support._source_bytes("tools/build_hia_slot_operations.py")
    tree = ast.parse(raw)
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "INPUTS" for t in node.targets)]
    if len(declarations) != 1:
        raise ValueError("Slot source declaration differs")
    names = ast.literal_eval(declarations[0].value)
    if type(names) is not tuple or len(names) != len(set(names)):
        raise ValueError("Slot source names differ")
    extra = ("tools/build_hia_slot_operations.py",
             "tests/hia_slot_operations_observer.py",
             "tests/hia_slot_operations_qualification_support.py",
             "tests/hia_slot_public_observer_v4.py",
             "tools/read_hia_slot_public_observations_v4.py",
             "tools/read_hia_slot_operations_observations.py",
             "tools/read_hia_slot_mechanical_observations.py",
             "tests/hia_slot_observer_capture.py",
             "tests/hia_independent_vm.py")
    for name in (*names, *extra):
        rows[name] = pin(support._source_bytes(name))
    return rows

def source_end(before, output):
    after = closure(Path(__ROOT__))
    save(output / "source-after.json", after)
    if after != before:
        raise ValueError("full declared component source changed")
    return len(after)

def prepare(root, output):
    from tests import hia_service_bootstrap_observer as observer
    from tests import hia_service_bootstrap_oracle as oracle
    from tests import hia_service_bootstrap_support as support
    from tests.hia_slot_operations_qualification_support import admit_cases, ORACLE_PREFIX, DERIVED_FILE
    if any(name == "hepta" or name.startswith("hepta.") for name in sys.modules):
        raise ValueError("input derivation must precede product import")
    before = closure(root)
    save(output / "source-before.json", before)
    basis, domain_raw = oracle.cases()
    basis_by_id = {case["id"]: case for case in basis}
    records, late = [], []
    for identity in oracle.BASIS_IDS:
        case = basis_by_id[identity]
        boundary = observer.CaseTerminal(case)
        actual, trace = oracle.observe(case, retain_world=boundary.retain)
        unused, frozen = observer.seal_record(actual, late.append)
        boundary.finish()
        records.append(frozen)
        del actual, trace, frozen
    all_cases = oracle.derive(basis, records)
    base = {"schema": "hepta.hia.service-bootstrap-base-inputs.v1",
            "cases": basis, "basis_ids": list(oracle.BASIS_IDS),
            "fault_families": list(oracle.FAMILIES), "original_domain": pin(domain_raw)}
    if pin(canonical(base) + b"\n") != BASE_INPUT_PIN:
        raise ValueError("complete original base input differs")
    complete = {"schema": "hepta.hia.service-bootstrap-complete-inputs.v1",
                "cases": all_cases, "base_domain": pin(domain_raw),
                "base_inputs": BASE_INPUT_PIN, "basis_observations": BASIS_OBSERVATIONS_PIN,
                "derived_only_from_original": True}
    full_raw = canonical(complete) + b"\n"
    if pin(full_raw) != COMPLETE_BOOT_PIN:
        raise ValueError("reconstructed entire historical 15830 input bytes differ")
    (output / "bootstrap-complete-inputs.json").write_bytes(full_raw)
    boot = selected(all_cases, BOOT_INDEXES, 15830)
    slot_all, slot_pin = admit_cases(root / ORACLE_PREFIX, root / DERIVED_FILE, "derived7574")
    if {key: slot_pin[key] for key in ("bytes", "sha256")} != SLOT_INPUT_PIN:
        raise ValueError("complete historical Slot input differs")
    slot = selected(slot_all, SLOT_INDEXES, 7574)
    save(output / "selection.json", {"schema": "hepta.vm.fixed-original-selection.v1",
        "source_head": HEAD, "slot": {"whole": SLOT_INPUT_PIN, "whole_count": 7574,
            "ordinals": list(SLOT_INDEXES), "cases": slot},
        "bootstrap": {"whole": COMPLETE_BOOT_PIN, "whole_count": 15830,
            "ordinals": list(BOOT_INDEXES), "cases": boot},
        "historical_basis_observation_pin_is_used_only_to_reconstruct_original_input": True,
        "whole_qualification": False, "original_1800_gates_rerun": False})
    source_end(before, output)
    save(output / "report.json", {"status": "FULL_INPUT_BYTES_RECONSTRUCTED_FIXED_SUBSET_ONLY",
        "slot_count": len(slot), "bootstrap_count": len(boot),
        "original_basis_cases_executed": len(records), "whole_qualification": False})

def profile_call(function, enabled):
    profile = cProfile.Profile() if enabled else None
    started = time.perf_counter_ns()
    value = profile.runcall(function) if profile is not None else function()
    elapsed = time.perf_counter_ns() - started
    rows = []
    if profile is not None:
        for (filename, line, name), (primitive, calls, own, cumulative, callers) in pstats.Stats(profile).stats.items():
            rows.append({"file": filename, "line": line, "function": name,
                "primitive_calls": primitive, "total_calls": calls,
                "self_seconds": own, "cumulative_seconds": cumulative,
                "callers": [{"file": key[0], "line": key[1], "function": key[2],
                             "counts": list(counts) if isinstance(counts, tuple) else counts}
                            for key, counts in sorted(callers.items())]})
        rows.sort(key=lambda row: (-row["cumulative_seconds"], row["file"], row["line"], row["function"]))
    return value, elapsed, rows

def run_slot(root, output, cases, selection_pin, lane, profiled):
    from tests import hia_slot_operations_observer as base
    from tests import hia_slot_public_observer_v4 as wrapper
    from tools import read_hia_slot_public_observations_v4 as reader
    from tests.hia_slot_operations_qualification_support import ORACLE_PREFIX
    oracle_root = root / ORACLE_PREFIX
    namespace = base.load_observer(oracle_root, "deferred-json-snapshots-v3")
    backend = base.prepare_backend(root, lane, None)
    writes = namespace["install_audit"](oracle_root, output)
    namespace["load_originals"](oracle_root)
    if backend is not None:
        base.bind_actual_public(namespace, backend)
    witness = wrapper.CollectorWitness(namespace, cases, selection_pin, oracle_root)
    try:
        with witness:
            value, elapsed, stats = profile_call(lambda: base.observe_all(namespace, cases, output), profiled)
    finally:
        base.unbind_actual_public(backend)
    started, stopped, failures, digest, worlds = value
    expected_ids = [case["id"] for case in cases]
    if started != expected_ids or stopped != expected_ids or failures or any(w.unraisable for w in worlds):
        raise ValueError("selected original Slot case did not complete")
    counts = reader.witness_counts(witness.document(), cases, selection_pin, oracle_root)
    records = [json.loads(row) for row in (output / "observations.jsonl").read_bytes().splitlines()]
    if len(records) != len(cases):
        raise ValueError("selected Slot stream length differs")
    with (output / "semantic-observations.jsonl").open("xb") as stream:
        for case, row in zip(cases, records):
            public, unused = reader.public_record(row, case, counts)
            stream.write(base.canonical(public) + b"\n")
    save(output / "collector-witness.json", witness.document())
    if backend is not None:
        if backend["retained_calls"] or backend["entry"].entries <= 0:
            raise ValueError("Slot VM entry bypassed or retained product called")
        entries = backend["entry"].entries
        if hasattr(backend["entry"], "dispatch") and backend["entry"].dispatch is None:
            raise ValueError("candidate IndependentMachine did not actually select prepared dispatch")
    else:
        entries = 0
    return {"body_nanoseconds": elapsed, "stats": stats, "entries": entries,
        "ordered_ids": expected_ids, "original_record_sha256": digest,
        "actual_audit_write_count": len(writes), "per_case_vm_limits": [4000000, 16777216, 128],
        "vm_entry": "tests.hia_independent_vm.IndependentMachine",
        "semantic_reader": "tools.read_hia_slot_public_observations_v4.public_record"}

def run_bootstrap(root, output, cases, lane, profiled):
    from tests import hia_service_bootstrap_observer as observer
    from tests import hia_service_bootstrap_oracle as oracle
    from tests import hia_service_bootstrap_support as support
    if lane == "original" and any(name == "hepta" or name.startswith("hepta.") for name in sys.modules):
        raise ValueError("original bootstrap imported product code")
    backend = None if lane == "original" else observer.Backend("vm", None, compatibility=True)
    streams = {name: (output / name).open("xb") for name in
        ("semantic-observations.jsonl", "raw-tracebacks.jsonl", "late-events.jsonl",
         "case-terminals.jsonl", "case-times.jsonl")}
    def late_sink(row):
        streams["late-events.jsonl"].write(oracle.canonical(row) + b"\n")
        streams["late-events.jsonl"].flush()
    unraisables = []
    original_hook = sys.unraisablehook
    def unraisable_hook(event):
        unraisables.append({"type": type(event.exc_value).__name__, "message": event.err_msg,
                            "object_type": type(event.object).__name__})
    sys.unraisablehook = unraisable_hook
    def execute():
        done = []
        for ordinal, case in enumerate(cases):
            begin = time.perf_counter_ns()
            boundary = observer.CaseTerminal(case)
            before_entries = 0 if backend is None else backend.image._entry.calls
            if backend is None:
                actual, trace = oracle.observe(case, retain_world=boundary.retain)
            else:
                functions, namespace, captured_builtins = backend.select(case)
                actual, trace = oracle.observe(case, functions=functions, namespace=namespace,
                                               captured_builtins=captured_builtins,
                                               retain_world=boundary.retain)
            observed = time.perf_counter_ns()
            actual_bytes, frozen_actual = observer.seal_record(actual, late_sink)
            streams["semantic-observations.jsonl"].write(actual_bytes + b"\n")
            streams["raw-tracebacks.jsonl"].write(oracle.canonical(trace) + b"\n")
            sealed = time.perf_counter_ns()
            terminal = boundary.finish()
            terminal_time = time.perf_counter_ns()
            streams["case-terminals.jsonl"].write(oracle.canonical(terminal) + b"\n")
            entries = 0 if backend is None else backend.image._entry.calls - before_entries
            streams["case-times.jsonl"].write(canonical({"ordinal": ordinal, "id": case["id"],
                "observe_nanoseconds": observed - begin, "seal_nanoseconds": sealed - observed,
                "terminal_nanoseconds": terminal_time - sealed, "vm_entries": entries}) + b"\n")
            for stream in streams.values():
                stream.flush()
            done.append(case["id"])
            del actual, trace, frozen_actual
        return done
    try:
        done, elapsed, stats = profile_call(execute, profiled)
    finally:
        sys.unraisablehook = original_hook
        # Late-events remains reachable by the original append-only sinks until
        # natural process terminal. Parent reads it only after child exit/reap.
        for name, stream in streams.items():
            if name != "late-events.jsonl":
                stream.close()
    if done != [case["id"] for case in cases] or unraisables:
        raise ValueError("selected bootstrap case or unraisable differs")
    entries = 0 if backend is None else backend.image._entry.calls
    if backend is not None:
        if entries <= 0 or backend.poison_calls:
            raise ValueError("bootstrap VM bypassed or retained complete body executed")
        from tools.hia_bootstrap_source_history import unchanged
        unchanged(root, backend.history_captures)
        save(output / "historical-source-binding.json", backend.compatibility_proof)
    return {"body_nanoseconds": elapsed, "stats": stats, "entries": entries,
        "ordered_ids": done, "per_case_vm_limits": [4000000, 16777216, 128],
        "vm_entry": "tests.hia_service_bootstrap_observer.VMEntry",
        "case_terminal": support.CASE_TERMINAL_SCHEMA, "unraisables": unraisables}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--kind", choices=("prepare", "slot", "bootstrap"), required=True)
    parser.add_argument("--lane", choices=("original", "vm"), default="original")
    parser.add_argument("--profiled", action="store_true")
    parser.add_argument("--execution-arm", choices=("original", "baseline", "candidate"), default="original")
    options = parser.parse_args()
    root = options.root.resolve(strict=True)
    output = options.output.resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    global __ROOT__
    __ROOT__ = str(root)
    sys.path.insert(0, str(root))
    started = time.monotonic()
    if options.kind == "prepare":
        prepare(root, output)
        return 0
    selection_raw = options.selection.read_bytes()
    selection = json.loads(selection_raw)
    if selection["source_head"] != HEAD:
        raise ValueError("selection source identity differs")
    declared = selection[options.kind]
    indexes = SLOT_INDEXES if options.kind == "slot" else BOOT_INDEXES
    whole = SLOT_INPUT_PIN if options.kind == "slot" else COMPLETE_BOOT_PIN
    count = 7574 if options.kind == "slot" else 15830
    if declared["ordinals"] != list(indexes) or declared["whole"] != whole or declared["whole_count"] != count:
        raise ValueError("selection does not bind original full input")
    cases = declared["cases"]
    if len(cases) != len(indexes) or len({case["id"] for case in cases}) != len(cases):
        raise ValueError("selected cases are incomplete")
    # Actual complete input bytes are read again in every child before selection.
    raw = (root / "tests/fixtures/hia_slot_operations_derived_r1/inputs.json").read_bytes() if options.kind == "slot" else (options.selection.parent / "bootstrap-complete-inputs.json").read_bytes()
    if pin(raw) != whole or selected(json.loads(raw)["cases"], indexes, count) != cases:
        raise ValueError("selected cases differ from complete immutable input")
    before = closure(root)
    save(output / "source-before.json", before)
    runtime = {"argv": sys.argv, "executable": sys.executable, "version": sys.version,
               "pid": os.getpid(), "pgid": os.getpgrp(), "cwd": os.getcwd()}
    execution = None
    execution_setup_started = time.perf_counter_ns()
    if options.lane == "vm":
        if options.execution_arm not in ("baseline", "candidate"):
            raise ValueError("explicit VM arm is required")
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import isolated_modules as selected_source
        selected_source.prepare(root, output / "execution", options.execution_arm, before)
        execution = selected_source.install(output / "execution", options.execution_arm, before)
    elif options.execution_arm != "original":
        raise ValueError("original observations cannot load candidate source")
    execution_setup_ns = time.perf_counter_ns() - execution_setup_started
    setup_started = time.monotonic()
    if options.kind == "slot":
        result = run_slot(root, output, cases, pin(selection_raw), options.lane, options.profiled)
    else:
        result = run_bootstrap(root, output, cases, options.lane, options.profiled)
    result["setup_and_body_seconds"] = time.monotonic() - setup_started
    result["execution_closure_setup_nanoseconds"] = execution_setup_ns
    result["setup_body_plus_execution_closure_seconds"] = result["setup_and_body_seconds"] + execution_setup_ns / 1e9
    result["source_files_before_after"] = source_end(before, output)
    if execution is not None:
        verified = selected_source.verify(output / "execution", options.execution_arm, before)
        if (verified["whole_files"] != execution["whole_files"]
                or verified["file_modes"] != execution["file_modes"]):
            raise ValueError("executed private source changed")
        result["execution_source_before"] = execution
        result["execution_source_after"] = verified
        result["execution_arm"] = options.execution_arm
    result.update({"schema": "hepta.vm.fixed-original-batch-diagnostic.v1",
        "status": "RECORDED_SUBSET_ONLY", "kind": options.kind, "lane": options.lane,
        "profiled": options.profiled, "source_head": HEAD, "runtime": runtime,
        "full_input_pin": whole, "selection_pin": pin(selection_raw),
        "selection_ordinals": list(indexes), "seconds": time.monotonic() - started,
        "whole_qualification": False, "original_1800_gate_rerun": False,
        "last_original_case_is_not_a_causal_deadlock_claim": True})
    save(output / "report.json", result)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
