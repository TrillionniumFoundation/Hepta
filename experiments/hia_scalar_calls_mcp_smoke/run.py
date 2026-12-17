#!/usr/bin/env python3
"""Additional canonical scalar-call MCP/SSH observation for an exact source pair.

This orchestration client is deliberately outside both product checkouts. The
original complete pair gate remains required. Only disposable GitHub-hosted
runners may start the existing OpenSSH fixture. No installed default is changed.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import traceback


METHOD = "independent_scalar_call_supplied_elf_validation"
SERVICE_PROFILE = "hia.agent.safe-core.scalar-calls-supplied-elf.x86_64.v1"
FIXTURE_PATH = "tests/hia_native_helper_mcp_integration.py"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def fixture_document():
    """All functions execute; the only public export is deliberately last."""
    param = {"name": "x", "type": "u32"}

    def operation(op, args, name, **attrs):
        return {"op": op, "args": args,
                "out": [{"name": name, "type": "u32"}], "attrs": attrs}

    def function(name, operations):
        return {"name": name, "params": [dict(param)], "returns": ["u32"],
                "effects": [], "entry": "entry", "blocks": [{"id": "entry",
                    "params": [dict(param)], "ops": operations,
                    "term": {"op": "ret", "values": ["v"]}}]}

    return {"schema": "hepta.hia.program.v8", "module": "scalar_calls_mcp",
            "exports": ["entry"], "functions": [
        function("helper", [operation("const", [], "one", value=1),
                            operation("int.add.wrap", ["x", "one"], "v")]),
        function("entry", [operation("call", ["x"], "a", function="helper"),
                           operation("call", ["a"], "v", function="helper")]),
    ]}


def load_fixture(runtime_source, expected):
    """Authenticate the reused fixture before executing its Python source."""
    require(re.fullmatch(r"[0-9a-f]{40}", expected) is not None, "full Runtime commit required")
    git = ["git", "--no-replace-objects", "-C", str(runtime_source)]
    actual = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True, timeout=15).strip()
    require(actual == expected, "Runtime checkout is not the selected commit")
    path = runtime_source / FIXTURE_PATH
    require(path.resolve(strict=True) == path and path.is_file(), "fixture must be an ordinary selected source")
    raw = path.read_bytes()
    tracked = subprocess.check_output([*git, "show", expected + ":" + FIXTURE_PATH], timeout=15)
    require(raw == tracked, "reused Runtime fixture differs from selected Git bytes")
    spec = importlib.util.spec_from_file_location("scalar_calls_runtime_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, sha256(raw).hexdigest()


def selected_profile(session):
    compiler = session.read_json(session.manifest["profile_manifests"]["compiler"])
    backend = session.read_json(session.manifest["profile_manifests"]["backend"])
    require(compiler.get("backend") == "hia-direct" and "producer" not in compiler,
            "scalar-call smoke requires the canonical direct compiler")
    require(backend.get("profile") == "hepta.hia.program.direct-linux-x86_64.v1"
            and backend.get("target") == "x86_64-unknown-linux-gnu"
            and "producer" not in backend and backend.get("self_hosted") is False,
            "scalar-call smoke must not select selfhost, ARM or Typed delivery")
    ref = session.profiles.get("validation_scalar_calls")
    require(ref is not None and ref != session.profiles["validation"],
            "the explicit scalar-call profile was not independently issued")
    profile = session.read_json(session.manifest["profile_manifests"]["validation_scalar_calls"])
    require(profile.get("method") == METHOD and profile.get("service_profile") == SERVICE_PROFILE
            and profile.get("claims") == ["lowering_refinement"]
            and profile.get("subject_kind") == "native_artifact"
            and profile.get("output_kind") == "shared" and profile.get("base_program") is None
            and profile.get("default_validation_profile_changed") is False
            and profile.get("execution_authority_granted") is False,
            "discovered scalar-call proof scope or default selection changed")
    return {"compiler": compiler, "backend": backend, "validation": profile, "reference": ref}


def checked_proof(session, response, built):
    result = response["result"]
    require(len(result["checks"]) == 1, "exactly one scalar-call claim is required")
    check = result["checks"][0]
    require(check["status"] == "proved" and check["checker"]["method"] == METHOD
            and check["execution_authority_granted"] is False,
            "independent scalar-call proof did not complete within its declared scope")
    receipt = session.read_json(result["verification_receipt"])
    evidence = session.read_json(check["evidence_artifact"])
    binding = evidence["artifact_binding"]
    require(receipt["validation_profile"] == session.profiles["validation_scalar_calls"]
            and evidence.get("method") == METHOD and binding["entry_symbols"] == ["entry"]
            and binding["function_symbols"] == ["helper", "entry"]
            and binding["native_artifact"] == built["native_artifact"]
            and binding["build_receipt"] == built["build_receipt"]
            and binding["final_image_sha256"] == built["native_artifact"]["sha256"]
            and evidence["validation"]["function"] == "entry",
            "proof is not bound to the true final public export and supplied final image")
    return {"result": result, "receipt": receipt, "evidence": evidence}


def budget_observation(state_root, context):
    """Read an exact existing counter; this observation cannot grant a budget."""
    path = state_root / "state.sqlite3"
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        connection.execute("PRAGMA query_only=ON")
        row = connection.execute(
            "SELECT used_native_ns,owner FROM execution_budgets WHERE context_id=?",
            (context["id"],)).fetchone()
    finally:
        connection.close()
    require(row is not None, "exact context lacks its retained execution budget")
    return {"context": context, "used_native_ns": row[0], "owner": row[1],
            "read_only": True, "execution_authority_granted": False}


def wrong_method_fixture(service, receipt):
    """One retained-metadata fault; this is not a public HIA tool."""
    from hepta.hia_proof_contract import SAFE_CORE_METHOD
    original, _ = service.store.get_json(receipt, kind="verification-receipt")
    service._verification(receipt, original["context"], original["candidate"])
    require(original["validation_profile"] == service.profiles["validation_scalar_calls"]
            and len(original["checks"]) == 1
            and original["checks"][0]["checker"]["method"] == METHOD,
            "fault fixture requires an actual issued scalar-call proof")
    altered = deepcopy(original)
    evidence, _ = service.store.get_json(altered["checks"][0]["evidence_artifact"],
                                        kind="verification-evidence")
    evidence["method"] = SAFE_CORE_METHOD
    altered["checks"][0]["evidence_artifact"] = service.store.json(evidence, "verification-evidence")
    return {"receipt": service.store.json(altered, "verification-receipt"),
            "original_receipt": receipt, "from_method": METHOD,
            "to_method": SAFE_CORE_METHOD, "fixture_only": True,
            "single_evidence_field_changed": "method"}


def consumer_main(argv):
    parser = argparse.ArgumentParser()
    for name in ("hepta", "runtime-source", "state-root", "artifact-root", "import-cache"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--expected-runtime-source", required=True)
    parser.add_argument("--installation-json", required=True)
    args = parser.parse_args(argv)
    helper, _ = load_fixture(args.runtime_source, args.expected_runtime_source)
    helper.prepare_source_imports([args.hepta, args.runtime_source], args.import_cache)
    sys.path.insert(0, str(args.hepta))
    from hepta.hia_agent_service import HIAAgentService
    service = HIAAgentService(args.state_root, artifact_roots=(args.artifact_root,))
    try:
        require(service.identities == json.loads(args.installation_json)
                and service.producer is None and service.hosted_scalar is None
                and service.typed_workspace is None,
                "consumer did not reopen the exact canonical installation")
        for raw in sys.stdin.buffer:
            request = json.loads(raw)
            try:
                action = request["action"]
                if action == "installation":
                    result = service.identities
                elif action == "wrong_method":
                    # Isolated retained-metadata fault injection. This is not a
                    # public HIA tool and does not claim an agent can forge proof.
                    result = wrong_method_fixture(service, request["receipt"])
                elif action == "acquire":
                    result = service.acquire_slot(request["slot"])
                elif action == "invoke":
                    result = service.invoke_lease(request["lease"], "entry", [35])
                elif action == "release":
                    result = service.release_slot(request["lease"])
                elif action == "inspect":
                    result = service.inspect_slot(request["slot"])
                elif action == "exit":
                    break
                else:
                    raise ValueError("unknown controlled consumer action")
                response = {"ok": True, "result": result}
            except Exception as exc:
                response = {"ok": False, "error": {"type": type(exc).__name__,
                    "code": getattr(exc, "code", None), "message": str(exc)}}
            sys.stdout.buffer.write(helper.encoded(response) + b"\n")
            sys.stdout.buffer.flush()
    finally:
        service.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "runtime-source", "hepta", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("runtime-source", "hepta-source", "worker-sha256", "backend-sha256", "catalog-sha256"):
        parser.add_argument("--expected-" + name, required=True)
    parser.add_argument("--allow-disposable-sshd", action="store_true")
    args = parser.parse_args(argv)
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode is True,
            "scalar-call integration requires Python -I -B")
    require(args.allow_disposable_sshd and os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
            "only an explicitly authorized disposable GitHub-hosted runner may start SSH")
    require(sys.platform == "linux" and os.uname().machine == "x86_64",
            "this supplied-ELF profile requires Linux x86_64")
    os.umask(0o077)
    runtime, runtime_source, hepta = (path.resolve() for path in
                                    (args.runtime, args.runtime_source, args.hepta))
    output = args.output.resolve()
    require(output.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()),
            "diagnostic output must be in this runner's temporary directory")
    output.mkdir(mode=0o700)
    private = output.with_name(output.name + ".private")
    private.mkdir(mode=0o700)
    state_root, inputs = private / "worker-state", output / "inputs"
    inputs.mkdir(mode=0o700)
    helper, fixture_sha = load_fixture(runtime_source, args.expected_runtime_source)
    report = {"schema": "hepta.runtime.scalar-calls-mcp-smoke.v1", "status": "STARTED",
        "checks": {}, "transport_sessions": [], "owner_observations": {},
        "scope": {"additional_to_original_pair_gate": True, "original_checks_replaced": False,
            "transport": "actual Rust stdio MCP to an actual SSH-owned Python HIA worker",
            "lease_is_mcp": False, "lease_transport": "separate authorized local consumer process",
            "backend": "hia-direct", "proof_profile": SERVICE_PROFILE,
            "public_export": "entry", "function_order": ["helper", "entry"],
            "whole_compiler_proof": False, "production_deployed": False,
            "default_profile_changed": False, "fixture_fault_is_public_tool": False,
            "copied_state_grants_execution_authority": False},
        "client_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "reused_runtime_fixture_sha256": fixture_sha}
    (output / "client.as-executed.py").write_bytes(Path(__file__).read_bytes())
    journal = (output / "calls.jsonl").open("xb")
    ssh = transport = consumer = client = None
    active_config = None
    cleanup_errors = []
    started = time.monotonic_ns()
    env = helper.clean_environment()
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    def save():
        report["elapsed_ns"] = str(time.monotonic_ns() - started)
        if client is not None:
            report["calls"] = client.records
        helper.write_json(output / "report.json", report)

    def check_sources():
        actual = [helper.source_import_inventory(root) for root in (hepta, runtime_source)]
        require(actual == report["python_source_imports"], "selected Python source changed")

    def close_transport():
        nonlocal transport
        if transport is not None:
            active = transport
            observed = {"initialize": transport.initialized,
                "protocol": transport.protocol_records, "stderr": transport.stderr(),
                "controller_state": active_config["state_dir"], "pid": active.process.pid}
            report["transport_sessions"].append(observed)
            try:
                active.close()
            finally:
                observed["returncode"] = active.process.poll()
                transport = None
                save()
            require(observed["returncode"] == 0,
                    "Rust MCP controller did not exit normally with status zero")

    def open_transport(config, name):
        nonlocal active_config, transport
        check_sources()
        path = output / name
        helper.write_json(path, config)
        active_config = config
        from tools.hia_agent_native_transport import MCPStdio
        transport = MCPStdio([str(runtime), "mcp", "--path", str(output),
                              "--runtime-config", str(path)],
                             cwd=runtime_source, env=ssh.env, timeout=180)

    def checked_call(tool, arguments):
        check_sources()
        response = transport.call(tool, arguments)
        check_sources()
        return response

    def keep_worker(label, call):
        value = helper.retain_selected_worker_report(transport, active_config, call,
            report["installation"], output, journal, directory_name="owner-" + label)
        report["owner_observations"][label] = value
        save()
        return value

    try:
        save()
        report["sources"] = {"runtime": helper.source_identity(runtime_source, args.expected_runtime_source),
                             "hepta": helper.source_identity(hepta, args.expected_hepta_source)}
        report["runtime_binary_sha256"] = helper.digest(runtime)
        report["python_source_imports"] = helper.prepare_source_imports(
            [hepta, runtime_source], private / "qualification-import-cache")
        sys.path.insert(0, str(hepta))
        from tools.hia_agent_native_qualification import ToolClient, Session
        command = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--installation-manifest"]
        installed = subprocess.run(command, cwd=hepta, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        (output / "installation.stdout.json").write_bytes(installed.stdout)
        (output / "installation.stderr.log").write_bytes(installed.stderr)
        require(installed.returncode == 0, "canonical worker installation failed")
        pins = json.loads(installed.stdout)
        expected = {"worker_sha256": args.expected_worker_sha256,
                    "backend_sha256": args.expected_backend_sha256,
                    "catalog_sha256": args.expected_catalog_sha256}
        require(pins == expected, "canonical installation differs from the frozen source identities")
        catalog_path = hepta / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        require(pins["catalog_sha256"] == helper.digest(catalog_path)
                == helper.digest(runtime_source / "src/mcp/hia_tool_catalog.json"),
                "Runtime and Hepta wire catalogs differ")
        report["installation"] = pins
        ssh = helper.DisposableSSH(private, output, env)
        ssh.start()
        config = {"state_dir": str(private / "controller-state"),
            "controller_workspace_roots": [str(output)], "hosts": {"loopback": {
                "execution_mode": "operator", "ssh_target": ssh.target, "platform": "linux",
                "remote_state_dir": str(private / "owner-state"), "allow_execute": True,
                "allow_write": True, "allow_job_network": True, "allow_detached_fallback": False,
                "allowed_read_path_prefixes": [str(hepta), str(output), str(private),
                                                str(Path(sys.executable).parent), "/usr/bin"],
                "allowed_write_path_prefixes": [str(private), str(output)]}},
            "hia_worker": {"host": "loopback", "python_executable": sys.executable,
                "working_directory": str(hepta), "state_root": str(state_root),
                "artifact_roots": [str(inputs)], **pins,
                "timeout_seconds": 120, "memory_max_bytes": 1073741824}}
        open_transport(config, "runtime-config.json")
        report["tools_list"] = transport.list_tools()
        expected_tools = {tool["name"] for tool in json.loads(catalog_path.read_bytes())["tools"]}
        require(expected_tools <= {tool["name"] for tool in report["tools_list"]},
                "actual Rust MCP tools/list omitted HIA tools")
        client = ToolClient(checked_call, catalog_path=catalog_path,
                            journal=lambda event: helper.record(journal, event))
        session = Session(client, prefix="scalar-calls-mcp/" + args.expected_hepta_source[:12])
        require(session.manifest["installation"] == pins, "MCP discovery lost canonical worker identity")
        report["discovery"] = session.discovery
        report["selected_profile"] = selected_profile(session)
        report["checks"]["actual_discovery_and_explicit_canonical_profile"] = True

        workload = {"schema": "hepta.hia.agent.workload.v1", "warmup_iterations": 0,
            "repetitions": 1, "cases": [{"function": "entry", "arguments": [value],
                "expected": {"status": "returned", "values": [(value + 2) & 0xffffffff]}}
                for value in (0, 35, 0xffffffff)]}
        session.freeze(workload, objective={"schema": "hepta.hia.agent.objective.v1",
            "metric": "artifact_bytes", "required_claims": ["core_admission", "lowering_refinement"],
            "allow_unchanged": True, "min_improvement_ratio": 0.0})
        document = fixture_document()
        helper.write_json(inputs / "program.json", document)
        candidate = session.import_program(document)
        admitted = session.verify(candidate)
        require(all(check["status"] == "proved" for check in admitted["checks"]), "Core admission failed")
        built = session.emit(candidate, receipts=[admitted["verification_receipt"]])
        built_receipt = session.read_json(built["build_receipt"])
        require(built.get("codegen_backend") == "hia-direct" and built_receipt["output_kind"] == "shared",
                "emission escaped the selected direct shared-image path")
        arguments = session.arguments(candidate=candidate, base_program=None,
            validation_profile=session.profiles["validation_scalar_calls"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": session.backend,
                     "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]})
        response = client.call("hia_verify", arguments)
        original_call = deepcopy(client.records[-1])
        report["proof"] = checked_proof(session, response, built)
        report["candidate"], report["build"], report["admission"] = candidate, built, admitted
        first_owner = keep_worker("proof-original", original_call)
        report["checks"]["supplied_final_elf_proof_of_true_last_export"] = True

        # First observe the original owner after a Rust controller restart.
        ids_before = helper.job_ids(transport, journal)
        close_transport()
        open_transport(config, "runtime-config-restart.json")
        require(client.call("hia_verify", arguments) == response
                and helper.job_ids(transport, journal) == ids_before,
                "controller restart did not replay the original proof owner exactly")
        report["checks"]["runtime_restart_same_key_without_new_job"] = True
        close_transport()

        # A separate disposable controller/owner namespace deliberately starts
        # one fresh SSH worker. The HIA state, request, profile and proof stay
        # identical. This exercises HIA's retained-proof replay, not just the
        # first Runtime controller's cached response; the completed call is not
        # an unknown operation being retried under a replacement key.
        fresh = deepcopy(config)
        fresh["state_dir"] = str(private / "fresh-controller-state")
        fresh["hosts"]["loopback"]["remote_state_dir"] = str(private / "fresh-owner-state")
        require(fresh["hia_worker"] == config["hia_worker"], "fresh replay changed worker authority")
        open_transport(fresh, "runtime-config-fresh-worker.json")
        require(client.call("hia_verify", arguments) == response, "fresh SSH worker changed retained proof replay")
        replay_call = deepcopy(client.records[-1])
        fresh_owner = keep_worker("proof-fresh-worker", replay_call)
        require(fresh_owner["owner"]["id"] != first_owner["owner"]["id"],
                "fresh replay did not execute a distinct owned SSH job")
        report["checks"]["fresh_ssh_worker_revalidates_same_retained_proof"] = True

        consumer = helper.Consumer([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
            "--consumer", "--hepta", str(hepta), "--runtime-source", str(runtime_source),
            "--expected-runtime-source", args.expected_runtime_source,
            "--state-root", str(state_root), "--artifact-root", str(inputs),
            "--import-cache", str(private / "consumer-import-cache"),
            "--installation-json", json.dumps(pins, sort_keys=True)],
            cwd=hepta, env=ssh.env, output=output, journal=journal)
        require(consumer.result("installation") == pins, "authorized consumer installation changed")
        old_args = deepcopy(arguments)
        old_args.update(request_key=session.key("default-proof"), validation_profile=session.profiles["validation"])
        old_proof = client.result("hia_verify", old_args)
        require(len(old_proof["checks"]) == 1 and old_proof["checks"][0]["status"] == "unsupported",
                "default single-function profile unexpectedly accepted calls")
        fault = consumer.result("wrong_method", receipt=response["result"]["verification_receipt"])
        require(fault["from_method"] == METHOD and fault["to_method"] != METHOD,
                "wrong-method control did not change its selected method")
        report["controlled_metadata_fault"] = fault
        before = budget_observation(state_root, session.context)
        refusals = {}
        for label, receipts in (
            ("missing_proof", [admitted["verification_receipt"]]),
            ("default_profile_unsupported", [admitted["verification_receipt"], old_proof["verification_receipt"]]),
            ("wrong_method", [admitted["verification_receipt"], fault["receipt"]]),
        ):
            rejected = client.call("hia_evaluate", session.arguments(
                baseline_artifact=built["native_artifact"], candidate_artifact=built["native_artifact"],
                build_receipt=built["build_receipt"], verification_receipts=receipts), expected_status="rejected")
            require(rejected["error"]["code"] == ("E_HIA_PROOF_SCOPE" if label == "wrong_method"
                                                   else "E_HIA_CLAIM_REQUIRED"),
                    "negative control failed for an unrelated reason")
            refusals[label] = rejected
            if label == "wrong_method":
                require(rejected["error"]["code"] == "E_HIA_PROOF_SCOPE", "wrong method was not rejected by proof scope")
                keep_worker("wrong-method-refusal", deepcopy(client.records[-1]))
        after = budget_observation(state_root, session.context)
        require(before == after and before["used_native_ns"] == "0" and before["owner"] is None,
                "unproved controls changed the retained native execution budget")
        report["rejections"] = refusals
        report["negative_control_budget"] = {"before": before, "after": after}
        report["checks"]["default_profile_missing_proof_and_wrong_method_refused"] = True

        receipts = [admitted["verification_receipt"], response["result"]["verification_receipt"]]
        evaluated = session.evaluate(built, built, receipts=receipts)
        require(evaluated["outcome"] == "unchanged" and evaluated["planned_workload_complete"] is True
                and evaluated["termination_confirmed"] is True,
                "proved shared image did not complete the unchanged workload")
        keep_worker("evaluation", deepcopy(client.records[-1]))
        slot = "scalar-calls-mcp-last-export"
        refused_adoption = client.call("hia_adopt", session.arguments(target_slot=slot,
            expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=built["native_artifact"],
            evaluation_receipt=evaluated["evaluation_receipt"],
            verification_receipts=[admitted["verification_receipt"]]), expected_status="rejected")
        require(refused_adoption["error"]["code"] == "E_HIA_CLAIM_REQUIRED", "unproved adoption failed for another reason")
        unchanged_slot = consumer.result("inspect", slot=slot)
        require(unchanged_slot["current"] == {"generation": "0", "epoch": "0"},
                "missing-proof adoption changed the destination slot")
        adoption = client.result("hia_adopt", session.arguments(target_slot=slot,
            expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=built["native_artifact"],
            evaluation_receipt=evaluated["evaluation_receipt"], verification_receipts=receipts))
        keep_worker("adoption", deepcopy(client.records[-1]))
        lease = consumer.result("acquire", slot=slot)
        try:
            actual = consumer.result("invoke", lease=lease)
            require(actual["status"] == "returned" and actual.get("values", actual.get("result")) == [37]
                    and actual["termination_confirmed"] is True
                    and actual["generation"] == adoption["current"]["generation"]
                    and actual["artifact"] == built["native_artifact"],
                    "authorized native lease did not execute the true entry(35) = 37")
        finally:
            released = consumer.result("release", lease=lease)
        require(released.get("released") is True, "lease release was not retained")
        stale = consumer.call("invoke", lease=lease)
        require(stale.get("ok") is False and stale.get("error", {}).get("code") == "E_HIA_LEASE",
                "released lease remained callable")
        report.update(evaluation=evaluated, adoption=adoption,
            refused_adoption=refused_adoption, unchanged_slot=unchanged_slot,
            lease={"lease": lease, "invocation": actual, "release": released, "released_refusal": stale})
        report["checks"]["fresh_workers_evaluate_and_adopt_exact_proved_image"] = True
        report["checks"]["authorized_true_export_lease_35_returns_37_and_releases"] = True
        report["sources_after"] = {"runtime": helper.source_identity(runtime_source, args.expected_runtime_source),
                                   "hepta": helper.source_identity(hepta, args.expected_hepta_source)}
        require(report["sources_after"] == report["sources"], "product source identities changed")
        report["checks"]["exact_product_sources_unchanged"] = True
        report["status"] = "PASS"
    except BaseException as exc:
        report["status"] = "HOLD"
        report["error"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    finally:
        # Reconcile only this fresh test controller's original jobs. Cleanup
        # cannot upgrade a failed observation. Nothing in the live runtime or a
        # different agent's namespace is read, cancelled or replaced.
        if transport is not None:
            try:
                owned = helper.job_ids(transport, journal)
                report["final_owned_jobs"] = []
                for ident in owned:
                    status = helper.generic_call(transport, "process_status",
                        {"host": "loopback", "job_id": ident}, journal)
                    if status.get("terminal_publication_confirmed") is not True:
                        if report["status"] == "PASS":
                            report["status"] = "HOLD"
                        helper.generic_call(transport, "process_cancel", {"host": "loopback", "job_id": ident}, journal)
                        status = helper.generic_call(transport, "process_wait",
                            {"host": "loopback", "job_id": ident, "timeout_seconds": 30}, journal)
                    if status.get("terminal_publication_confirmed") is not True:
                        cleanup_errors.append("original owned job termination unconfirmed: " + ident)
                    report["final_owned_jobs"].append(status)
                if report["status"] != "PASS" and client is not None:
                    failed = {row["response"]["operation"]["job_id"] for row in client.records
                        if row.get("response", {}).get("status") in {"unknown", "accepted"}
                        and isinstance(row["response"].get("operation"), dict)
                        and row["response"]["operation"].get("host") == "loopback"
                        and isinstance(row["response"]["operation"].get("job_id"), str)}
                    report["failed_worker_outputs"] = []
                    for ident in sorted(failed):
                        require(ident in owned, "failed response names a foreign controller job")
                        report["failed_worker_outputs"].append(helper.retain_failed_worker_output(
                            transport, ident, output, journal, directory_name="failed-worker-" + ident))
            except Exception as exc:
                cleanup_errors.append("owned job reconciliation: " + str(exc))
        if consumer is not None:
            try:
                try:
                    consumer.close()
                finally:
                    report["consumer_exit"] = {"pid": consumer.process.pid,
                                               "returncode": consumer.process.poll()}
                require(report["consumer_exit"]["returncode"] == 0,
                        "authorized consumer did not exit normally with status zero")
            except Exception as exc:
                cleanup_errors.append("consumer: " + str(exc))
        try:
            close_transport()
        except Exception as exc:
            cleanup_errors.append("MCP: " + str(exc))
        if not cleanup_errors and state_root.exists():
            try:
                # Closed byte copies are retained diagnostics, not the original
                # inode/lease custody and never a replacement execution token.
                shutil.copytree(state_root, output / "closed-worker-state")
            except Exception as exc:
                cleanup_errors.append("closed state snapshot: " + str(exc))
        if ssh is not None:
            try:
                cleanup_errors.extend(ssh.close())
            except Exception as exc:
                cleanup_errors.append("SSH: " + str(exc))
        report["cleanup_errors"] = cleanup_errors
        if cleanup_errors:
            report["status"] = "HOLD"
        save()
        journal.close()
    print(json.dumps({"status": report["status"], "output": str(output / "report.json"),
                      "checks": report["checks"]}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--consumer":
        consumer_main(sys.argv[2:])
    else:
        raise SystemExit(main())
