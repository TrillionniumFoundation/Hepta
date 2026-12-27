"""Read-only audit of original capacity-v97 M0-M3 artifacts. No compiler execution.

The output contains only fixed stage names, digests, counts and closed status fields.
Run on the original machine with the original script, checkout and retained files.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

DRIVER_SHA = "b8cd8587edbf61ce2ca77ff3142e0a91e18f0c322a19dfe28bf8ac3665cd675a"
OWNER_SHA = "1c507ab9a1b67f80aecba5690c4057d6b19100cfd0e83e1681cf4add63b673eb"
SCHEMA = "hepta.audit.external-capacity-v97-retained-artifacts.v1"
PHASE = "startup"


class Mismatch(Exception):
    pass


def expect(condition, code):
    if not condition:
        raise Mismatch(code)


def digest(value):
    return sha256(value).hexdigest()


def same(a, b):
    return run.wire(a) == run.wire(b)


def load_driver():
    path = Path(__file__).resolve().with_name("run_v97.py")
    expect(path == path.resolve(strict=True) and digest(path.read_bytes()) == DRIVER_SHA, "driver_pin")
    spec = importlib.util.spec_from_file_location("v97_generation_predicates", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    expect(digest(path.read_bytes()) == DRIVER_SHA, "driver_changed")
    return module


def check_owner(cap, folder, value, argv, *, parent=None, interrupted=False):
    controller = parent is None
    seconds = 180 if controller else 20
    run.validate_owner(value, seconds=seconds, interrupted=interrupted)
    name = "controller-owner.json" if controller else "owner.json"
    prefix = "controller" if controller else "child"
    raw = cap.take(folder / name, value["receipt_sha256"], 4 << 20)
    owner = json.loads(raw)
    expect(same(owner, {k: v for k, v in value.items()
                        if k not in ("receipt_sha256", "supervisor_returncode")}), "owner_copy")
    request = json.loads(cap.take(folder / (name + ".request.json"), owner["request_sha256"], 262144))
    start = request["started_ns"]
    command = request["command"]
    expect(type(command) is list and command and Path(command[0]).is_absolute(), "python_identity")
    expected = {"schema": "hepta.hia.selfhost-process-owner.v1",
                "command": [command[0], "-I", "-S", "-B", str(run.DRIVER), *argv],
                "cwd": str(folder), "env": run.CLEAN_ENV, "parent_pid": owner["parent_pid"],
                "stdout_path": str(folder / (prefix + ".stdout.raw")),
                "stderr_path": str(folder / (prefix + ".stderr.raw")),
                "receipt_path": str(folder / name), "started_ns": start,
                "deadline_ns": start + seconds * 10**9, "qualification_seconds": seconds,
                "cleanup_seconds": 3, "implementation_sha256": OWNER_SHA}
    expect(same(request, expected) and owner["schema"] == expected["schema"]
           and owner["implementation_sha256"] == OWNER_SHA and owner["platform"] == "linux"
           and owner["subreaper_enabled"] is True and owner["qualification_started"] is True,
           "owner_request")
    cleanup = owner["cleanup"]
    expect(cleanup["attempted"] is True and cleanup["deadline_exceeded"] is False
           and 0 <= cleanup["elapsed_ns"] <= 3 * 10**9, "cleanup_deadline")
    events = owner["events"]
    pid = owner["qualification_pid"]
    def only(kind):
        rows = [r for r in events if r["kind"] == kind and r["pid"] == pid]
        expect(len(rows) == 1, "event_count")
        return rows[0]
    launch = only("qualification_started")["monotonic_ns"]
    terminal = only("qualification_exit_observed")
    exit_ns = terminal["monotonic_ns"]
    reaped = only("owned_child_reaped")
    expect(start <= launch <= exit_ns < request["deadline_ns"]
           and exit_ns <= cleanup["started_ns"] <= reaped["monotonic_ns"]
           <= cleanup["started_ns"] + cleanup["elapsed_ns"]
           and terminal["si_status"] == (15 if interrupted else 0)
           and reaped["returncode"] == value["returncode"], "owner_event_chain")
    observed = sorted((r["pid"], r["start_ticks"]) for r in owner["direct_and_adopted_children"])
    reaped_ids = sorted((r["pid"], r["start_ticks"]) for r in events if r["kind"] == "owned_child_reaped")
    expect(observed and observed == reaped_ids and len(set(observed)) == len(observed), "owned_children")
    if parent is not None:
        expect(owner["parent_pid"] == parent["pid"] and command[0] == parent["python"]
               and parent["launch"] <= start and cleanup["started_ns"] + cleanup["elapsed_ns"]
               <= parent["exit"], "parent_child_lineage")
    return {"pid": pid, "python": command[0], "launch": launch, "exit": exit_ns,
            "start": start, "finish": cleanup["started_ns"] + cleanup["elapsed_ns"]}


def check_modules(folder, native, stage, policy, selection, observer, transport, workspace, files):
    from experiments.hia_word64_consumers.word64_products import reconcile_compiled_result

    class Current:
        capture_file = staticmethod(selection.capture_file)
        ROLES = policy.OWNER_ROLES

    expect(observer.reconcile_mutable_files(folder, native, Current) == 20, "module_backings")
    expect(reconcile_compiled_result(folder, native, Current, transport, "f0", workspace) == 10,
           "module_lineage")
    policy.check_entry(native["result"]["entry"])
    run.check_module_products(policy, files)
    capacities = [{k: obs[k] for k in ("sequence", "role", "source_bytes", "output_bytes", "workspace_bytes")}
                  for obs in native["observations"]]
    expect(same(capacities, stage["role_capacities"])
           and stage["construction_status"] == native["result"]["status"], "module_summary")


def check_pairs(folder, native, stage, spec, context, timer):
    build, policy, selection, complete, sample, reference = context
    pairs = run.reconcile_pairs(folder, native, spec, build, policy, selection, complete, sample, reference)
    expect(same(pairs, stage["pairs"]), "pair_copy")
    clock = timer["launch"]
    for row in native["observations"]:
        expect(clock <= row["native_started_ns"] <= row["native_finished_ns"] <= timer["exit"],
               "invocation_order")
        clock = row["native_finished_ns"]
    if spec["kind"] == "interruption":
        expect(not pairs and native["product_admitted"] is False and native["native_calls"] == 1
               and native["signal_after_native_return"] == "SIGTERM", "interruption")
        return 0
    result = native["result"]
    slot = spec["kind"] in ("slot", "owners")
    expect(result["candidate_image_sha256"] == (policy.IMAGE_SHA if slot else policy.COLD_IMAGE_SHA)
           and result["reference_image_sha256"] == policy.COLD_IMAGE_SHA
           and result["slot_entry_offset"] == (policy.ENTRY_OFFSET if slot else None)
           and result["actual_candidate_calls"] == result["actual_reference_calls"] == len(pairs)
           and len(pairs) * 2 == spec["native_calls"]
           and all(p["full_output_equal"] is True and p["full_workspace_equal"] is True for p in pairs),
           "pair_equality")
    return len(pairs)


def verify(args):
    global PHASE, run
    expect(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and
           not any(k.startswith(("HEPTA_", "HIA_")) for k in os.environ), "isolated_python")
    run = load_driver()
    os.environ.update(run.CLEAN_ENV)
    expect(all(run.valid_digest(h, 64) for h in [args.module_manifest_sha256, args.report_sha256])
           and (args.result_sha256 is None or run.valid_digest(args.result_sha256, 64)), "pins")
    PHASE = "source"
    root, out = run.validate_external_paths(args.baseline_root, args.output)
    expect(out.is_dir() and out == args.output, "output_path")
    build, policy, selection, observer, transport, _, _ = run.bootstrap(root, out)
    from experiments.hia_word64_consumers.word64_partition_binding import partition, bind_partition

    baseline = run.verify_baseline(root)
    checkout = run.check_checkout(policy)
    cap = run.Captures(selection)
    report_raw = cap.take(out / "report.json", args.report_sha256)
    report = json.loads(report_raw)
    result_raw = cap.take(out / "result.json", args.result_sha256)
    result = json.loads(result_raw)
    inputs_id = report["inputs_sha256"]
    inputs = json.loads(cap.take(out / "inputs.json", inputs_id))
    expect(all(row["schema"] == run.SCHEMA and row["profile"] == run.PROFILE
               for row in (inputs, result, report)), "schema")
    expect(result["status"] == "EXPERIMENT_COMPLETED" and report["status"] == "PASS"
           and result["report_sha256"] == args.report_sha256
           and result["completed_transitions"] == report["completed_transitions"] == 3
           and result["completed_native_calls"] == report["completed_native_calls"] == 175
           and report["all_published_products_reconciled_after_ECHILD"] is True
           and same(report["plan"], run.PLAN) and len(report["stages"]) == 19,
           "completion")
    implementation = inputs["implementation"]
    expect(same(inputs["baseline"], baseline) and same(report["baseline"], baseline)
           and same(implementation, report["implementation"])
           and same(implementation["checkout"], checkout)
           and implementation["included_in_current_source_checkout"] is False, "baseline")
    _, captures = run.check_implementation(selection, root, DRIVER_SHA, implementation["files"])
    source, source_caps = policy.capture_sources()
    expect(run.SOURCE_MAP_SHA256 == inputs["source_map_sha256"] == digest(source)
           and cap.take(out / "source-before.json") == source == cap.take(out / "source-after.json"),
           "source_map")
    complete = cap.take(root / "examples/hia_bootstrap/selfhost.hepta", policy.SOURCE_SHA)
    sample = cap.take(root / "examples/hia_bootstrap/bytesum.hepta")
    workspace, facts = partition(complete, "compiler", 4)
    bind_partition(workspace, facts, "compiler", 4)
    run.check_workspace(policy, complete, workspace)
    expect(inputs["compiler_source_sha256"] == policy.SOURCE_SHA
           and cap.take(out / "compiler.workspace.json", inputs["workspace_sha256"]) == workspace
           and cap.take(out / "compiler.partition.json") == facts, "partition")

    PHASE = "installation"
    manifest = Path(inputs["module_manifest"])
    expect(manifest.is_absolute() and args.module_manifest_sha256 == inputs["module_manifest_sha256"],
           "manifest_pin")
    selected = run.select_m0(policy, manifest, args.module_manifest_sha256)
    expect(same(selected.identity(), inputs["m0_selection"]), "m0_identity")
    names = ("compiled.linked", *(f"module-{i:03d}.o" for i in range(4)), "cold-compiler.image.bin")
    expect(set(inputs["seed"]) == set(names), "seed_names")
    seed = {}
    for name in names:
        seed[name] = cap.take(out / "seed" / name, inputs["seed"][name])
        expect(seed[name] == cap.take(manifest.parent / name, selected.value["files"][name]["sha256"]),
               "seed_bytes")
    run.check_module_products(policy, seed)
    reference = seed["cold-compiler.image.bin"]
    expect(digest(reference) == policy.COLD_IMAGE_SHA and len(reference) == policy.COLD_IMAGE_BYTES, "cold")
    _, _, abi = transport.unpack_linked(seed["compiled.linked"], tuple(seed[n] for n in names[1:5]),
                                        transport.public_entry_symbol("f0"))
    policy.check_entry(abi)
    context = build, policy, selection, complete, sample, reference

    PHASE = "controller"
    controller = check_owner(cap, out, result["owner"], [
        "--driver-sha256", DRIVER_SHA, "--baseline-root", str(root), "--expected-baseline-head", checkout["head"],
        "--module-manifest", str(manifest), "--module-manifest-sha256", args.module_manifest_sha256,
        "--output", str(out), "--controller"])
    expect(same(report["budgets"], {"controller_wall_seconds": 180, "stage_wall_seconds": 20,
        "stage_cpu_seconds": 10, "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20,
        "cleanup_seconds": 3, "classic_buffer_bytes": 1 << 20,
        "module_role_allocations": "original role-specific arena_sizes"}), "budgets")
    expect(same(report["scope"], {"installed_module_compiler_execution_requested": True,
        "installed_module_compiler_actually_executed": True, "worker_complete_compiler_object_executions": 0,
        "default_worker_profile_changed": False, "MCP_execution_authority_added": False,
        "cold_qualification_inherited": False, "release_qualified": False,
        "Python_B0_invocations": 0, "host_partition_framing_and_ownership_retained": True}), "scope")

    admitted, stages, generations = {}, [], []
    previous = controller["launch"]
    n_pairs = n_modules = n_interruptions = 0
    for spec, stage in zip(run.PLAN, report["stages"], strict=True):
        PHASE = name = spec["stage"]
        folder = out / name
        expect(stage["stage"] == name and stage["native_calls_reconciled"] is True, "stage_inventory")
        pin = stage["admission_sha256"]
        admission, files = run.load_admission(out, name, pin, cap, inputs_id)
        for key in ("stage", "status", "owner", "artifacts", "native_calls", "elapsed_seconds"):
            expect(same(admission[key], stage[key]), "stage_copy")
        request_id = admission["request_sha256"]
        request = json.loads(cap.take(folder / "request.json", request_id))
        expect(request["stage"] == name and same(request["prior"],
               {key: admitted[key] for key in spec["dependencies"]}), "previous_generation")
        interrupted = spec["kind"] == "interruption"
        timing = check_owner(cap, folder, stage["owner"], [
            "--baseline-root", str(root), "--expected-baseline-head", checkout["head"],
            "--driver-sha256", DRIVER_SHA, "--output", str(folder),
            "--child", "--request-sha256", request_id], parent=controller, interrupted=interrupted)
        expect(previous <= timing["start"], "sequential_stages")
        previous = timing["finish"]
        native_name = "interrupted-call.json" if interrupted else "native-result.json"
        native = json.loads(cap.take(folder / native_name, admission["native_sha256"], run.LIMIT))
        expect(native["schema"] == run.SCHEMA and native["stage"] == name
               and native["request_sha256"] == request_id and type(native["observations"]) is list
               and len(native["observations"]) == spec["native_calls"], "observations")
        if not interrupted:
            expect(policy.completed_owner(stage["owner"]) and native["source_unchanged"] is True
                   and native["completed_native_calls"] == spec["native_calls"], "native_completion")
        if spec["kind"] == "modules":
            check_modules(folder, native, stage, policy, selection, observer, transport, workspace, files)
            expect(all(files[key] == seed[key] for key in names[:5]), "generation_module_bytes")
            n_modules += len(native["observations"])
        else:
            n_pairs += check_pairs(folder, native, stage, spec, context, timing)
            n_interruptions += int(interrupted)
            if spec["kind"] == "owners":
                for role in policy.OWNER_ROLES:
                    expect(files[role + ".image.bin"] == cap.take(manifest.parent / (role + "-owner.image.bin")),
                           "generation_owner_bytes")
        admitted[name] = pin
        stages.append({"stage": name, "calls": spec["native_calls"], "admission_sha256": pin,
                       "receipt_sha256": stage["owner"]["receipt_sha256"],
                       "native_sha256": admission["native_sha256"], "request_sha256": request_id,
                       "artifact_sha256": {k: digest(raw) for k, raw in files.items()}})
        if spec["kind"] == "flat-2":
            g = spec["generation"]
            generation_raw = cap.take(out / f"generation-{g}.json")
            expected = {"schema": run.SCHEMA, "profile": run.PROFILE, "generation": g,
                        "inputs_sha256": inputs_id, "status": "ACTUAL_GENERATION_EXECUTED",
                        "stages": [s for s in report["stages"] if s["stage"].startswith(f"m{g}-")]}
            expect(same(json.loads(generation_raw), expected), "generation_summary")
            generations.append({"generation": g, "sha256": digest(generation_raw),
                                "calls": sum(row["native_calls"] for row in expected["stages"]),
                                "compiler_sha256": digest(files["compiler.image.bin"])})

    PHASE = "final"
    expect((n_pairs, n_modules, n_interruptions) == (72, 30, 1) and
           [g["calls"] for g in generations] == [31, 48, 48, 48], "call_counts")
    counts = {"candidate_compiler_invocations": n_pairs, "reference_compiler_invocations": n_pairs,
              "actual_owner_invocations": n_modules, "controlled_interruption_invocations": n_interruptions,
              "completed_native_calls": 2 * n_pairs + n_modules + n_interruptions}
    expect(all(report[k] == v for k, v in counts.items()), "count_copy")
    cap.recheck()
    selected.check()
    for item in captures:
        item.recheck()
    expect(policy.capture_sources() == (source, source_caps) and run.verify_baseline(root) == baseline
           and run.check_checkout(policy) == checkout, "source_custody")
    return {"schema": SCHEMA, "status": "RETAINED_ARTIFACTS_RECONCILED", "checkout": checkout,
            "driver_sha256": DRIVER_SHA, "process_owner_sha256": OWNER_SHA,
            "verifier_sha256": digest(Path(__file__).read_bytes()), "result_sha256": digest(result_raw),
            "result_independently_pinned": args.result_sha256 is not None, "report_sha256": args.report_sha256,
            "controller_receipt_sha256": result["owner"]["receipt_sha256"], "inputs_sha256": inputs_id,
            "manifest_sha256": args.module_manifest_sha256, "source_map_sha256": digest(source),
            "workspace_sha256": digest(workspace), "seed_sha256": {k: digest(v) for k, v in seed.items()},
            "original_echild_receipts": 1 + len(stages), "original_guarded_backings": 2 * counts["completed_native_calls"],
            "equal_full_buffer_pairs": n_pairs, "original_calls": counts, "generations": generations,
            "stages": stages, "native_calls_during_review": 0, "release_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="Original generation output, read only")
    parser.add_argument("--module-manifest-sha256", required=True)
    parser.add_argument("--report-sha256", required=True)
    parser.add_argument("--result-sha256")
    args = parser.parse_args()
    try:
        summary = verify(args)
    except Exception as exc:
        print(json.dumps({"schema": SCHEMA, "status": "HOLD", "phase": PHASE,
                          "condition": str(exc) if isinstance(exc, Mismatch) else type(exc).__name__,
                          "line": last_line(exc.__traceback__)}))
        return 1
    print(json.dumps(summary, sort_keys=True, indent=2))
    return 0


def last_line(trace):
    line = None
    while trace is not None:
        if trace.tb_frame.f_code.co_filename == __file__:
            line = trace.tb_lineno
        trace = trace.tb_next
    return line


if __name__ == "__main__":
    raise SystemExit(main())
