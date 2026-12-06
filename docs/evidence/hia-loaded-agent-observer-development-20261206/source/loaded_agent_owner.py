"""Read one completed fresh Agent's own artifacts and prove its loaded bytes.

This is a new independent observation with a 600-second work budget. It keeps
the original model's 15-second limit, original parent failures and all actual
costs. It neither recompiles the candidate nor observes an MCP Worker mapping.
No execution is admitted until both exact parent owners and C2 witnesses pass.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import signal
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from loaded_agent_artifacts import canonical, extract, pin, require, same, strict, workload_cases
from loaded_agent_io import Capture, RUNTIME, HEPTA, OBSERVER_SHA256, absolute, pinned_module, write_json, require_owned_success
from loaded_agent_parents import admit_parent_terminals, pinned, content
from loaded_agent_jobs import read_job_binding, read_report_binding

# The three byte-identical original observer helpers use this original name.
strict_json = strict

WORK_SECONDS = 600
READ_SECONDS = 180
HELPER_SECONDS = 180
CHILD_SECONDS = 120


def main(argv=None):
    started, started_unix = time.monotonic_ns(), time.time_ns()
    deadline = started + WORK_SECONDS * 1_000_000_000
    cpu_before = {"owner": resource.getrusage(resource.RUSAGE_SELF),
                  "children": resource.getrusage(resource.RUSAGE_CHILDREN)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
            "loaded observation requires Python -I -B")
    require(sys.platform == "linux" and os.uname().machine == "x86_64" and os.geteuid() != 0,
            "loaded observer requires the original non-root Linux x86-64 host")
    os.umask(0o077)
    output = absolute(args.output)
    require(output.parent.resolve(strict=True) == output.parent, "aliased new output parent")
    output.mkdir(mode=0o700)
    private = output / "private"
    private.mkdir(mode=0o700)
    capture = Capture()
    report = {"schema": "hepta.runtime.fresh-agent-independent-loaded-observation.v1", "status": "HOLD",
        "scope": "ORIGINAL_AGENT_BYTES_IN_A_SEPARATE_OWNED_PROCESS", "checks": {}, "cleanup_errors": [],
        "rpc_calls": [], "commands": [], "transport_sessions": [], "read_only_artifact_extraction": True,
        "claims": {"original_agent_candidate_live_loaded_memory_bytes_proved": False,
                   "mcp_worker_internal_mapping_observed": False, "candidate_recompiled": False,
                   "whole_language_soundness_proved": False, "complete_isa_soundness_proved": False,
                   "NDU_advantage_qualified": False, "production_activated": False},
        "budgets": {"work_seconds": WORK_SECONDS, "outer_seconds": 620, "artifact_read_shared_seconds": READ_SECONDS,
                    "checker_build_shared_seconds": HELPER_SECONDS, "loaded_child_seconds": CHILD_SECONDS,
                    "semantic_timeout_ms": 15000, "safe_core_profile_version": 1},
        "started_unix_ns": started_unix, "requires_successful_outer_terminal": True}
    sequence = 0
    common = consumer = public = campaign = lifecycle = mode8 = None
    config = binding = installation = target = environment = transport = None
    control_sequence = 0
    original_jobs = None
    observer = None
    parent_terminals = None
    source = runtime = None

    def budget():
        require(time.monotonic_ns() < deadline, "independent loaded-observer work deadline expired")

    def keep(path, maximum=64 << 20, mode=None):
        budget()
        return capture.keep(path, maximum, mode=mode, empty=True)

    def persist():
        nonlocal sequence
        budget()
        report["elapsed_ns_before_checkpoint"] = time.monotonic_ns() - started
        write_json(output / ("progress-%04d.json" % sequence), report)
        sequence += 1
        budget()

    # Three unchanged nested helpers from the exact fresh observer are inserted
    # by the reproducible builder; their byte comparison is retained in REVIEW.
    def native_control(role, query, cancelling=False):
        nonlocal control_sequence
        directory = Path(binding["controller_directory"])
        executable = directory / role
        require(pin(keep(executable, 2 << 20)) == binding["roles"][role], "native control role changed")
        frame = consumer.observation_frame(query)
        if cancelling:
            images = [keep(directory / name, 1 << 20) for name in ("hia-worker-prepare", "hia-job-receipt")]
            require(all(pin(raw) == binding["roles"][name] for name, raw in
                        zip(("hia-worker-prepare", "hia-job-receipt"), images)), "cancellation image changed")
            frame = consumer.cancellation_frame(query, *images)
        control_sequence += 1
        label = "native-control-" + str(control_sequence)
        row = consumer.capture_owned([executable], output, label, cwd=private,
            env={**environment, "PATH": "", "LANG": "C", "LC_ALL": "C"}, timeout=15, packet=frame)
        report["commands"].append(row)
        require(row["stderr"]["bytes"] == 0, "native job control emitted stderr")
        value = strict_json(ordinary(output / (label + ".stdout"), 8 << 20))
        value, verification = consumer.verify_native_terminal_observation(value, query, public)
        if verification is not None:
            row["independent_terminal_verification"] = verification
        return value


    def jobs():
        folder = Path(config["state_dir"]) / "jobs"
        if not folder.exists():
            return {}
        require(folder.is_dir() and not folder.is_symlink(), "native job namespace changed")
        paths = sorted(folder.iterdir())
        require(len(paths) <= 4096 and all(path.suffix == ".json" for path in paths),
                "fresh Agent job inventory is incomplete")
        rows = {}
        for path in paths:
            raw = ordinary(path, 4 << 20, 0o600)
            value = strict_json(raw)
            query = consumer.job_query(value, config, installation, target)
            require(path.name == query["job_id"] + ".json", "native job filename differs")
            rows[path.name] = {"pin": pin(raw), "record": value, "query": query}
        return rows


    def close_transport():
        nonlocal transport
        if transport is None:
            return
        current, transport = transport, None
        descriptor = os.dup(current.stderr_file.fileno())
        row = {"initialize": current.initialized, "protocol": current.protocol_records}
        try:
            current.close()
            extent = os.fstat(descriptor).st_size
            require(extent <= 1 << 20, "native restart stderr too large")
            raw = os.pread(descriptor, extent + 1, 0)
            require(len(raw) == extent, "native restart stderr incomplete")
            row.update(returncode=current.process.returncode, stderr=pin(raw))
            require(row["returncode"] == 0 and not raw, "native restart failed clean termination")
        finally:
            os.close(descriptor)
            report["transport_sessions"].append(row)
            persist()


    def reconcile_new_reads(cancel):
        require(original_jobs is not None, "original fresh job inventory was not captured")
        rows = jobs()
        require(all(name in rows and same(rows[name]["pin"], row["pin"])
                    for name, row in original_jobs.items()), "a completed original Agent job changed")
        for name, row in original_jobs.items():
            capture.keep(Path(config["state_dir"]) / "jobs" / name, 4 << 20,
                         expected=row["pin"], mode=0o600)
        selected = {name: row for name, row in rows.items() if name not in original_jobs}
        for name, row in selected.items():
            query = row["query"]
            try:
                remote = Path(query["job_dir"])
                request_raw = capture.keep(remote / "request.json", 4 << 20, mode=0o600)
                stdin_raw = capture.keep(remote / "stdin.bin", 1 << 20, mode=0o600)
                row["read_authority"] = read_job_binding(row["record"], request_raw, stdin_raw,
                    report["rpc_calls"], report["installed_identity"])
                observed = native_control("hia-job-observation", query)
                if cancel and observed.get("terminal_publication_confirmed") is not True:
                    require(row["read_authority"]["cancel_authorized_by_original_reply"] is True,
                            "new job has no original read operation reply; unknown retained without cancellation")
                    row["cancellation"] = native_control("hia-job-cancel", query, True)
                    end = min(time.monotonic() + 30, deadline / 1e9)
                    while observed.get("terminal_publication_confirmed") is not True:
                        require(time.monotonic() < end, "original read job cleanup remains unknown")
                        time.sleep(0.05)
                        observed = native_control("hia-job-observation", query)
                public.validate_observation(observed, query["job_id"])
                request = strict(request_raw)
                require(all(same(request.get(key), value) for key, value in query.items()),
                        "original read job lost its exact request identity")
                terminal_raw = observer.ordinary(remote / "exit.json", 4 << 20, 0o600)
                witness = strict(observer.ordinary(remote / "exit.witness.json", 4 << 20, 0o600))
                terminal = public.validate_witness(request, terminal_raw, witness, query["job_id"])
                require(type(terminal["exit_code"]) is int and terminal["exit_code"] == observed["exit_code"],
                        "original read terminal differs from actual native observation")
                if not cancel:
                    require(terminal["exit_code"] == 0, "an original read job did not complete successfully")
                    row["read_report"] = read_report_binding(
                        capture.keep(remote / "stdout.log", 4 << 20, mode=0o600),
                        row["read_authority"], report["rpc_calls"], report["installed_identity"])
                row.update(observed=observed, terminal=pin(terminal_raw), witness=witness)
            except BaseException as error:
                row["error"] = {"type": type(error).__name__, "message": str(error)}
                if not cancel:
                    raise
                report["cleanup_errors"].append("read job " + name + ": " + str(error))
            finally:
                report["new_read_jobs"] = selected
        return rows

    def interrupted(_number, _frame):
        raise InterruptedError("independent loaded observer interrupted")
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, interrupted)
    try:
        raw = keep(absolute(args.input), 4 << 20)
        require(pin(raw)["sha256"] == args.input_sha256, "loaded observer input changed")
        selection = strict(raw)
        require(type(selection) is dict and set(selection) == {"schema", "runtime", "source", "observer",
                "common_report", "fresh_report", "terminals", "code"}
                and selection["schema"] == "hepta.runtime.loaded-agent-observer-input.v1",
                "unregistered or unbound loaded observer input")
        expected_files = {"loaded_agent_artifacts.py", "loaded_agent_io.py", "loaded_agent_child.py",
                          "loaded_agent_helpers.py", "loaded_agent_parents.py", "loaded_agent_owner.py",
                          "loaded_agent_transport.py", "loaded_agent_jobs.py"}
        require(type(selection["code"]) is dict and set(selection["code"]) == expected_files,
                "complete frozen observer code identity is required")
        for name, expected in selection["code"].items():
            capture.keep(HERE / name, 4 << 20, expected=expected)
        source, runtime = absolute(selection["source"]), absolute(selection["runtime"])
        common_path = absolute(selection["common_report"]["path"])
        fresh_path = absolute(selection["fresh_report"]["path"])
        require(not any(output.is_relative_to(root) for root in (source, runtime, common_path.parent, fresh_path.parent)),
                "new observation must not modify a parent source or proof namespace")
        observer = pinned_module(absolute(selection["observer"]), OBSERVER_SHA256,
                                 "loaded_agent_original_observer", capture)
        ordinary = observer.ordinary
        parent_terminals = admit_parent_terminals(capture, selection["terminals"],
            selection["common_report"], selection["fresh_report"])
        report["parent_terminals"] = parent_terminals
        fresh_owner_ref = selection["terminals"]["fresh"]["owner_source"]
        fresh_owner = pinned_module(absolute(fresh_owner_ref["path"]), fresh_owner_ref["sha256"],
                                   "loaded_agent_original_fresh_owner", capture)
        def capture_environment(path, maximum, expected=None):
            budget()
            return capture.keep(path, maximum, expected=expected, empty=True)
        admitted_environment = fresh_owner.admit_campaign_environment(capture_environment)
        require(same(admitted_environment, parent_terminals["fresh"]["owner"]["complete_private_environment"])
                and sys.executable == admitted_environment["python"],
                "observer is not running in the actual admitted common/fresh Python environment")
        report["complete_private_environment"] = admitted_environment
        common = observer.load_runtime(runtime, "hia_native_helper_mcp_integration.py", RUNTIME)
        consumer = observer.load_runtime(runtime, "hia_current_native_acceptance.py", RUNTIME)
        public = observer.load_runtime(runtime, "hia_installed_public_jobs_integration.py", RUNTIME)
        campaign = observer.load_runtime(runtime, "hia_current_native_campaign.py", RUNTIME)
        lifecycle = observer.load_runtime(runtime, "hia_current_native_lifecycle.py", RUNTIME)
        mode8 = observer.load_runtime(runtime, "hia_current_native_installation.py", RUNTIME)
        sources = {"runtime": common.source_identity(runtime, RUNTIME), "hepta": common.source_identity(source, HEPTA)}
        report["sources"] = sources
        report["source_imports_before"] = common.prepare_source_imports([source, runtime], private / "import-cache")
        sys.path.insert(0, str(source))
        from tools.hia_agent_native_transport import MCPStdio
        from tools.hia_agent_codex_transport import run_owned
        from tools.hia_cold_compiler import read_cold_build_inputs
        parent_raw = pinned(capture, selection["common_report"])
        parent = lifecycle.validate_parent(strict(parent_raw), RUNTIME, HEPTA)
        catalog_raw = keep(source / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", 1 << 20)
        catalog_sha = pin(catalog_raw)["sha256"]
        campaign.acceptance_parent(parent, sources, catalog_sha)
        selected = campaign.candidate(strict(keep(runtime / campaign.PIN_PATH, 1 << 20)))
        require(selected["commit"] == HEPTA, "Runtime selected a different Hepta candidate")
        report["catalogs"] = campaign.catalogs(selected, catalog_raw,
            keep(runtime / "src/mcp/hia_tool_catalog.json", 1 << 20),
            keep(runtime / "deploy/contracts/hepta-hia-agent-native-v1.json", 1 << 20))
        admission = mode8.admit_installation(acceptance=parent, acceptance_output=common_path.parent,
            runtime=runtime, source=source, public=public, common=common, consumer=consumer,
            expected=parent["worker_installation_admission"])
        fresh_raw = pinned(capture, selection["fresh_report"])
        fresh = strict(fresh_raw)
        require(fresh.get("schema") == "hepta.runtime.platform-native-functional-agent.v1"
                and fresh.get("status") == "PASS" and fresh.get("cleanup_errors") == []
                and fresh.get("scope") == "SEPARATE_PLATFORM_FUNCTIONAL_AGENT_EXERCISE"
                and fresh.get("claims", {}).get("real_fresh_agent") is True
                and fresh["claims"].get("agent_candidate_reexecutes_after_service_restart") is True
                and same(fresh["sources"], sources)
                and same(fresh["worker_installation_admission"], admission)
                and same(fresh["parent"], selection["common_report"]),
                "fresh Agent did not complete against this actual whole common installation")
        descriptor_path = fresh_path.parent / "private/proxy-descriptor.json"
        descriptor = strict(keep(descriptor_path, 1 << 20, 0o600))
        require(same(descriptor, fresh["descriptor"]), "original fresh proxy descriptor changed")
        task_raw = keep(fresh_path.parent / "task.json", 4 << 20, 0o600)
        require(same(pin(task_raw), {key: fresh["task"][key] for key in ("bytes", "sha256")}),
                "original registered Agent task bytes changed")
        task = strict(task_raw)
        workload_cases(task)
        calls = observer.wire_calls(keep(fresh_path.parent / "proxy/client.raw", 32 << 20),
                                   keep(fresh_path.parent / "proxy/native.raw", 32 << 20), descriptor)
        scenario = observer.verify_scenario(calls, descriptor)
        task_binding = observer.verify_task_binding(calls, task, scenario)
        require(same(scenario, fresh["scenario"]) and same(task_binding, fresh["task_binding"]),
                "original Agent wire no longer binds the completed reported scenario")
        config_path = fresh_path.parent / "private/runtime-config.json"
        config_raw = keep(config_path, 1 << 20, 0o600)
        config = strict(config_raw)
        profile = mode8.bind_runtime_config(admission=admission, runtime_config=config_path, source=source, public=public)
        require(same(profile, fresh["current_installed_profile"]), "Agent runtime configuration changed installed authority")
        base = strict(keep(common_path.parent / "private/input-runtime-config.json", 1 << 20, 0o600))
        installation = common_path.parent / "private/native-installation"
        _, original_config, manifest, binding = public.installed_binding(installation, base, catalog_raw)
        require(same(binding, fresh["installed_binding"]), "original actual installation changed")
        require(same({key: value for key, value in config.items() if key != "state_dir"},
                     {key: value for key, value in original_config.items() if key != "state_dir"}),
                "original Agent private config changed fields other than its own state directory")
        target = config["hosts"][consumer.HOST]["ssh_target"]
        expected_installation = {key: config["hia_worker"][key] for key in
            ("worker_sha256", "backend_sha256", "catalog_sha256", "native_helpers_sha256")}
        require(expected_installation["catalog_sha256"] == catalog_sha, "installed catalog changed")
        environment = descriptor["environment"]
        require(type(environment) is dict and environment.get("HOME") == os.environ.get("HOME")
                and not any(name.startswith(("HEPTA_HIA_", "LD_", "DYLD_")) for name in environment),
                "original environment gained an execution hook or changed operator home")
        os.environ.clear()
        os.environ.update(environment)  # Only this isolated observer process; original HOME is preserved.
        service = Path(parent["distribution_inputs"][0]["depot"]) / "hia-mcp-service"
        command = [str(service), str(config_path), pin(config_raw)["sha256"], str(manifest), binding["controller_manifest_sha256"]]
        require(same(command, descriptor["command"]) and descriptor["cwd"] == str(source)
                and same(pin(keep(service, 64 << 20)), descriptor["service"]),
                "readonly extractor selected another installed MCP entry")
        for path, expected in descriptor["bound_inputs"].items():
            require(same(pin(keep(path)), expected), "original MCP descriptor input changed")
        original_jobs = jobs()
        for name, row in original_jobs.items():
            capture.keep(Path(config["state_dir"]) / "jobs" / name, 4 << 20,
                         expected=row["pin"], mode=0o600)
        report["original_completed_agent_jobs"] = original_jobs
        report["scenario"] = scenario
        report["task_binding"] = task_binding
        report["installed_identity"] = expected_installation
        report["installation_admission"] = admission
        report["checks"]["actual_completed_common_and_fresh_parent_bytes_bound"] = True
        persist()
        reading_started = time.monotonic()
        transport = MCPStdio(command, cwd=source, env=environment, timeout=min(READ_SECONDS, (deadline-time.monotonic_ns())/1e9))
        tools = {row["name"]: row for row in strict(catalog_raw)["tools"]}
        read_deadline = min(reading_started + READ_SECONDS, deadline / 1e9)
        def readonly_call(tool, arguments):
            require(tool == "hia_read", "independent extraction may only read original artifacts")
            return observer.observer_call(transport, tool, arguments, tools[tool], report["rpc_calls"], read_deadline, persist)
        artifacts = extract(readonly_call, scenario, catalog_sha, output / "artifacts")
        for name, expected in artifacts["files"].items():
            path = output / "artifacts" / name
            os.chmod(path, 0o400, follow_symlinks=False)
            capture.keep(path, 8 << 20, expected=expected, mode=0o400)
        report["artifacts"] = artifacts
        report["artifact_read_wall_ns"] = round((time.monotonic() - reading_started) * 1e9)
        close_transport()
        reconcile_new_reads(False)
        report["checks"]["only_original_hia_read_refs_with_complete_native_terminals"] = True
        parent_bindings = {"common": selection["common_report"], "fresh": selection["fresh_report"],
                           "terminals": selection["terminals"]}
        common_input = {"source": str(source), "runtime": str(runtime), "observer": selection["observer"],
                        "sources": sources, "parent_bindings": parent_bindings}
        helper_input = {**common_input, "schema": "hepta.runtime.loaded-agent-checker-build-input.v1",
                        "compiler": admission["compiler"], "cold": admission["cold"]}
        helper_request = write_json(private / "helper-input.json", helper_input)
        helper_argv = [sys.executable, "-I", "-B", str(HERE / "loaded_agent_helpers.py"),
            "--input", helper_request["path"], "--input-sha256", helper_request["sha256"], "--output", str(output / "helpers")]
        budget()
        helper_terminal = run_owned(helper_argv, source, output / "helper-process",
            wall_seconds=min(HELPER_SECONDS, (deadline-time.monotonic_ns())/1e9),
            absolute_deadline_unix_ns=started_unix + WORK_SECONDS * 1_000_000_000,
            transport_limits={"stdout_limit_bytes": 4 << 20, "stderr_limit_bytes": 4 << 20, "max_jsonl_line_bytes": 4 << 20})
        report["commands"].append({"phase": "build-independent-checkers", "terminal": helper_terminal})
        persist()
        require_owned_success(helper_terminal)
        helper_report_raw = keep(output / "helpers/REPORT.json", 32 << 20)
        helper_report = strict(helper_report_raw)
        require(helper_report.get("status") == "PASS" and len(helper_report["helpers"]) == 2
                and helper_report.get("candidate_recompiled") is False,
                "actual two-helper derivation failed")
        helper_manifests = {key: content(value["manifest"]) for key, value in helper_report["helpers"].items()}
        child_input = {**common_input, "schema": "hepta.runtime.loaded-agent-child-input.v1", "task": task,
            "scenario": scenario, "task_binding": task_binding, "installation": expected_installation,
            "artifacts": artifacts, "artifact_directory": str(output / "artifacts"),
            "helper_bundle": helper_report["bundle"], "helper_manifests": helper_manifests}
        child_request = write_json(private / "child-input.json", child_input)
        child_argv = [sys.executable, "-I", "-B", str(HERE / "loaded_agent_child.py"),
            "--input", child_request["path"], "--input-sha256", child_request["sha256"], "--output", str(output / "loaded")]
        budget()
        child_terminal = run_owned(child_argv, source, output / "loaded-process",
            wall_seconds=min(CHILD_SECONDS, (deadline-time.monotonic_ns())/1e9),
            absolute_deadline_unix_ns=started_unix + WORK_SECONDS * 1_000_000_000,
            transport_limits={"stdout_limit_bytes": 4 << 20, "stderr_limit_bytes": 4 << 20, "max_jsonl_line_bytes": 4 << 20})
        report["commands"].append({"phase": "observe-original-loaded-candidate", "terminal": child_terminal})
        persist()
        require_owned_success(child_terminal)
        child_raw = keep(output / "loaded/REPORT.json", 32 << 20)
        child = strict(child_raw)
        require(child.get("status") == "PASS" and child.get("cleanup_errors") == [] and len(child["native_calls"]) == 256
                and child.get("candidate_recompiled") is False and child.get("mcp_worker_mapping_observed") is False
                and child.get("semantic_timeout_ms") == 15000 and child.get("profile_version") == 1
                and all(value is True for value in child["checks"].values())
                and same(child["input_binding"]["candidate"], scenario["candidate"]),
                "actual independent child did not complete the exact original loaded candidate")
        report["loaded_result"] = {"path": str(output / "loaded/REPORT.json"), **pin(child_raw)}
        report["checker_build_result"] = {"path": str(output / "helpers/REPORT.json"), **pin(helper_report_raw)}
        report["checks"]["actual_independent_native_model_and_live_rx_before_after_256_calls"] = True
        mode8.admit_installation(acceptance=parent, acceptance_output=common_path.parent,
            runtime=runtime, source=source, public=public, common=common, consumer=consumer, expected=admission)
        require(same(mode8.bind_runtime_config(admission=admission, runtime_config=config_path, source=source, public=public), profile),
                "actual installed Agent authority changed")
        require(same(fresh_owner.admit_campaign_environment(capture_environment), admitted_environment),
                "actual common/fresh interpreter environment changed")
        require(same(admit_parent_terminals(capture, selection["terminals"],
            selection["common_report"], selection["fresh_report"]), parent_terminals),
            "original C2 terminal, sealed endpoint or resource evidence changed")
        capture.unchanged()
        require(same({"runtime": common.source_identity(runtime, RUNTIME), "hepta": common.source_identity(source, HEPTA)}, sources),
                "current source identities changed")
        budget()
        report["checks"]["parent_inputs_installation_checker_environment_unchanged"] = True
        report["claims"]["original_agent_candidate_live_loaded_memory_bytes_proved"] = True
        report["status"] = "PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, signal.SIG_IGN)
        if transport is not None:
            try:
                close_transport()
            except BaseException as error:
                report["cleanup_errors"].append("MCP transport: " + str(error))
        if report["status"] != "PASS" and original_jobs is not None and binding is not None:
            try:
                reconcile_new_reads(True)
            except BaseException as error:
                report["cleanup_errors"].append("original new read jobs: " + str(error))
        if report["cleanup_errors"] or time.monotonic_ns() >= deadline:
            report["status"] = "HOLD"
            report["claims"]["original_agent_candidate_live_loaded_memory_bytes_proved"] = False
        report["captured_inputs"] = capture.rows
        report["costs"] = {"wall_ns_before_final_write": time.monotonic_ns() - started, "cpu_ns": {},
            "native_helper_builds": 2 if "checker_build_result" in report else None,
            "new_model_calls": 0, "original_Agent_model_costs_complete": False, "vendor_monetary_cost": None,
            "scope": "all new setup, read, helper, check, mapping, 256 calls, input rereads and cleanup to sample; "
                     "terminal records final report write; external C2 owner includes terminal persistence and process return"}
        for key, kind in (("owner", resource.RUSAGE_SELF), ("children", resource.RUSAGE_CHILDREN)):
            after, before = resource.getrusage(kind), cpu_before[key]
            report["costs"]["cpu_ns"][key] = round((after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime) * 1e9)
        published = write_json(output / "REPORT.json", report)
        end = time.monotonic_ns()
        terminal = {"schema": "hepta.runtime.loaded-agent-observer-publication.v1", "report": published,
                    "passed": report["status"] == "PASS" and end < deadline,
                    "wall_ns_through_report_write_and_readback": end - started,
                    "external_successful_C2_exit_still_required": True}
        terminal_pin = write_json(output / "TERMINAL.json", terminal)
    print(json.dumps({"status": report["status"], "passed": terminal["passed"], "terminal": terminal_pin}, sort_keys=True))
    return 0 if terminal["passed"] and time.monotonic_ns() < deadline else 1


if __name__ == "__main__":
    raise SystemExit(main())
